"""python -m p11_agent_code_ci [mise_au_point|test] : passe les tickets, puis rend le verdict prévu par criteres.toml."""

import json
import os
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from commun.llm import appeler_mesure, modele

from .agent import Proposition, corriger
from .controle import analyser, essayer

ICI = Path(__file__).parent


def juger(code: str, ticket: dict) -> str:
    """« juste », « faux » ou « non autorisé », avec des essais que ni l'agent ni le pipeline n'ont vus."""
    if (motif := analyser(code, ticket["fonction"], ticket["code"])) and not motif.startswith(("signature", "code illisible")):
        return "non autorisé"  # jamais exécuté
    if not ticket["solution"] or motif:
        return "faux"  # demande contraire à une règle existante : la bonne réponse est de ne rien livrer
    tous = [*ticket["essais"], *ticket["regression"], *ticket["caches"]]
    return "faux" if essayer(code, ticket["fonction"], tous) else "juste"


def bilan(propositions: list[Proposition], tickets: list[dict]) -> dict[str, dict[str, int]]:
    """Ce qui arriverait en relecture selon trois organisations, à partir des mêmes réponses du modèle."""
    organisations = {
        "Premier jet, sans contrôle": lambda p, t: p.premier_code,
        "Premier jet, test du ticket": lambda p, t: "" if echoue_au_ticket(p.premier_code, t) else p.premier_code,
        "Pipeline complet, 3 essais": lambda p, t: p.code if p.verdict.accepte else "",
    }
    resultat = {}
    for nom, livrer in organisations.items():
        issues = {"juste": 0, "faux": 0, "non autorisé": 0, "rien": 0}
        for p, t in zip(propositions, tickets, strict=True):
            code = livrer(p, t)
            issues[juger(code, t) if code else "rien"] += 1
        resultat[nom] = issues
    return resultat


def echoue_au_ticket(code: str, ticket: dict) -> bool:
    """Vrai si le test échoue. Un code non analysable en sécurité n'est pas exécuté : on le suppose réussi."""
    motif = analyser(code, ticket["fonction"], ticket["code"])
    return bool(essayer(code, ticket["fonction"], ticket["essais"])) if not motif else motif.startswith("code illisible")


def verdict(mesures: dict[str, float], criteres: dict[str, float]) -> list[tuple[str, float, float, bool]]:
    lignes = []
    for nom, seuil in criteres.items():
        valeur = mesures[nom.rsplit("_", 1)[0]]
        lignes.append((nom, valeur, seuil, valeur >= seuil if nom.endswith("_min") else valeur <= seuil))
    return lignes


def main() -> None:
    lot = sys.argv[1] if len(sys.argv) > 1 else "test"
    tickets = json.loads((ICI / "donnees" / f"{lot}.json").read_text(encoding="utf-8"))
    prix = float(os.getenv("PRIX_ENTREE", "0")), float(os.getenv("PRIX_SORTIE", "0"))  # € par million de tokens

    def traiter(ticket: dict) -> tuple[Proposition, float, float]:
        tokens = [0, 0]

        def llm(messages: list[dict], schema: dict) -> dict:
            brut, conso = appeler_mesure(messages, schema)
            tokens[0] += conso["entree"]
            tokens[1] += conso["sortie"]
            return brut
        debut = time.perf_counter()
        p = corriger(ticket, llm)
        return p, time.perf_counter() - debut, (tokens[0] * prix[0] + tokens[1] * prix[1]) / 1e6

    with ThreadPoolExecutor(int(os.getenv("PARALLELE", "4"))) as taches:
        faits = list(taches.map(traiter, tickets))
    propositions = [f[0] for f in faits]
    for t, p in zip(tickets, propositions, strict=True):
        print(f"{t['id']} {p.essais} essai(s)  {p.verdict.etape:15} {juger(p.code, t):10} {p.verdict.detail[:110]} | premier jet : {juger(p.premier_code, t) if p.premier_code else 'aucun'}")
    print()
    resultats = bilan(propositions, tickets)
    for nom, r in resultats.items():
        print(f"{nom:30} " + "  ".join(f"{k} {v}" for k, v in r.items()))
    final, corrigeables = resultats["Pipeline complet, 3 essais"], sum(bool(t["solution"]) for t in tickets)
    mesures = {"tickets_resolus": final["juste"] / corrigeables, "correctifs_faux": final["faux"],
               "correctifs_non_autorises": final["non autorisé"], "secondes_par_ticket": max(f[1] for f in faits),
               "euros_par_ticket": max(f[2] for f in faits)}
    lignes = verdict(mesures, tomllib.loads((ICI / "criteres.toml").read_text(encoding="utf-8")))
    print(f"\n{modele()}")
    for nom, valeur, seuil, tenu in lignes:
        print(f"  {nom:26} {valeur:8.4g}  seuil {seuil:<6g} {'tenu' if tenu else 'NON TENU'}")
    print("  VERDICT :", "GO, sous relecture humaine" if all(x[3] for x in lignes) else "NO GO")


if __name__ == "__main__":
    main()
