"""Éprouve le service déployé : des utilisateurs posent des questions pendant qu'on casse quelque chose.

    python3 -m p09_prototype_service.epreuves <reglage> [epreuve ...]      à lancer depuis la racine, avec Python seul
"""

import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

ICI = Path(__file__).parent
ADRESSE = "http://localhost:8089"
QUESTION = {"question": "Combien de temps attendre avant d'ouvrir le capot après avoir coupé Q1 ?"}


def outil(*arguments: str) -> str:
    r = subprocess.run(["bash", str(ICI / "local.sh"), *arguments], capture_output=True, text=True, check=False)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return r.stdout.strip()


def k(*arguments: str) -> str:
    return outil("k", "-n", "assistant", *arguments)


def signal(nom: str, programme: str) -> None:
    """Agit sur un seul processus, depuis le nœud : le programme n'est pas prévenu."""
    outil("noeud", "sh", "-c", f"kill -{nom} $(pgrep -f '[p]09_prototype_service.{programme}' | head -n 1)")


def poser(cle: str) -> tuple[str, float, str]:
    """Une question, sans nouvel essai : on compte ce que l'utilisateur verrait."""
    requete = urllib.request.Request(f"{ADRESSE}/questions", json.dumps(QUESTION).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {cle}"})
    debut, version = time.perf_counter(), ""
    try:
        with urllib.request.urlopen(requete, timeout=30) as r:
            version = r.headers["X-Version"]
            issue = "reponse" if "5 minutes" in json.load(r)["reponse"] else "reponse fausse"
    except urllib.error.HTTPError as e:
        issue = {503: "refus clair (503)", 429: "refus clair (429)"}.get(e.code, f"erreur {e.code}")
    except (OSError, ValueError) as e:
        issue = f"coupure ({type(getattr(e, 'reason', e)).__name__})"
    return issue, time.perf_counter() - debut, version


def charge(utilisateurs: int, secondes: float, incident=None, a: float = 5) -> dict:
    """Chaque utilisateur enchaîne les questions. L'incident survient « a » secondes après le début."""
    cle = dict(ligne.split() for ligne in (ICI / "local" / "cles.txt").read_text().splitlines())["technicien"]
    mesures, fin = [], time.perf_counter() + secondes
    debut = time.perf_counter()

    def utilisateur() -> None:
        while time.perf_counter() < fin:
            depart = time.perf_counter() - debut
            mesures.append((depart, *poser(cle)))
            if not mesures[-1][1].startswith("reponse"):
                time.sleep(0.5)  # un humain ne reclique pas mille fois par seconde
    fils = [threading.Thread(target=utilisateur) for _ in range(utilisateurs)]
    for f in fils:
        f.start()
    if incident:
        time.sleep(a)
        incident()
    for f in fils:
        f.join()
    durees = sorted(m[2] for m in mesures if m[1] == "reponse")
    refus = sorted(m[2] for m in mesures if m[1].startswith("refus"))
    rates = [m[0] for m in mesures if m[1] != "reponse"]
    return {"questions": len(mesures), "issues": dict(Counter(m[1] for m in mesures)),
            "sans_reponse_de_a": [round(min(rates), 1), round(max(rates), 1)] if rates else None,
            "mediane_s": round(durees[len(durees) // 2], 2) if durees else None,
            "p95_s": round(durees[int(len(durees) * 0.95)], 2) if durees else None,
            "attente_max_s": round(max(m[2] for m in mesures), 1),
            "refus_mediane_s": round(refus[len(refus) // 2], 2) if refus else None,
            "versions": dict(Counter(m[3] for m in mesures if m[3]))}


def deployer(reglage: str, image: str) -> None:
    outil("deployer", f"-var=reglage={reglage}", f"-var=image={image}", "-var=questions_par_minute=1000000")


def pods() -> list[str]:
    return k("get", "pods", "-l", "app=assistant", "-o", "name").split()


def attendre(reglage: str) -> None:
    k("rollout", "status", "deployment/assistant", "--timeout=120s")
    voulu = 2 if reglage == "service" else 1
    for _ in range(60):
        if len(pods()) == voulu and poser("x")[0] == "erreur 401":
            return
        time.sleep(1)
    raise RuntimeError("le service n'est pas revenu à l'état normal")


def main() -> None:
    reglage, *choix = sys.argv[1:]

    def tuer() -> None:
        signal("KILL", "service:creer")

    def absent() -> None:
        k("scale", "deployment/simulateur", "--replicas=0")
        signal("KILL", "simulateur")  # sinon il finit tranquillement de répondre
        time.sleep(15)
        k("scale", "deployment/simulateur", "--replicas=1")

    def fige() -> None:
        signal("STOP", "simulateur")  # accepte les connexions, ne répond plus
        time.sleep(30)
        signal("CONT", "simulateur")
    epreuves = {
        "calme": lambda: charge(6, 10),
        "mise_a_jour": lambda: charge(6, 25, lambda: deployer(reglage, "assistant:1.1")),
        "version_cassee": lambda: charge(6, 25, lambda: deployer(reglage, "assistant:1.2-cassee")),
        "exemplaire_tue": lambda: charge(6, 20, tuer),
        "modele_absent": lambda: charge(6, 40, absent),
        "modele_fige": lambda: charge(6, 55, fige),
        "surcharge": lambda: charge(60, 15),
    }
    for nom in choix or epreuves:
        deployer(reglage, "assistant:1.0")
        attendre(reglage)
        resultat = {"reglage": reglage, "epreuve": nom, **epreuves[nom]()}
        resultat["redemarrages"] = k("get", "pods", "-l", "app=assistant", "-o",
                                     "jsonpath={.items[*].status.containerStatuses[0].restartCount}")
        print(json.dumps(resultat, ensure_ascii=False), flush=True)
        with (ICI / "epreuves.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(resultat, ensure_ascii=False) + "\n")
    deployer(reglage, "assistant:1.0")


if __name__ == "__main__":
    main()
