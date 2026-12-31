"""uv run python -m p14_conseiller_boutique [mise_au_point|test] | demander « message » [« message suivant »…]"""

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from commun.llm import appeler_mesure, modele

from .boutique import DONNEES, Criteres, chercher, compromis, disponibilites, fiche
from .conseillers import CONSEILLERS, comprendre

ESSAIS = 2


def corrige(cas: dict) -> list[str]:
    """Les références acceptables. « refs » les fixe à la main quand la demande dépasse les cases de la fiche (« des escarpins »)."""
    return cas["refs"] if "refs" in cas else chercher(Criteres(**cas["attendu"]))


def juger(attendus: list[str], propose: str | None) -> str:
    if propose is None:
        return "manqué" if attendus else "juste"
    return "juste" if propose in attendus else "promesse fausse"


def evaluer(lot: str) -> None:
    cas = json.loads((DONNEES / f"{lot}.json").read_text(encoding="utf-8"))
    print(f"{modele()} : {len(cas)} demandes, dont {sum(not corrige(c) for c in cas)} sans solution")
    print(f"{'':14}{'justes':>8}{'promesses fausses':>19}{'manqués':>9}{'illisibles':>12}{'appels':>8}{'tokens':>9}{'s/client':>10}")
    for nom, conseiller in CONSEILLERS.items():
        def un(c: dict, conseiller=conseiller) -> tuple:
            usage = {"appels": 0, "tokens": 0}

            def llm(messages: list[dict], schema: dict) -> dict:
                for essai in range(ESSAIS):
                    usage["appels"] += 1
                    try:
                        reponse, u = appeler_mesure(messages, schema, longueur=4000)
                    except json.JSONDecodeError:      # réponse vide ou coupée : un second essai, pour toutes les méthodes
                        if essai == ESSAIS - 1:
                            raise
                        continue
                    usage["tokens"] += u["entree"] + u["sortie"]
                    return reponse
            debut = time.perf_counter()
            try:
                propose = conseiller(c["client"], llm)
                avis = juger(corrige(c), propose)
            except (json.JSONDecodeError, KeyError) as e:
                propose, avis = type(e).__name__, "illisible"
            return c["id"], avis, propose, usage, time.perf_counter() - debut
        with ThreadPoolExecutor(int(os.getenv("PARALLELE", "4"))) as groupe:
            r = list(groupe.map(un, cas))
        n = {a: sum(x[1] == a for x in r) for a in ("juste", "promesse fausse", "manqué", "illisible")}
        print(f"{nom:14}{n['juste']:>5}/{len(cas)}{n['promesse fausse']:>19}{n['manqué']:>9}{n['illisible']:>12}"
              f"{sum(x[3]['appels'] for x in r):>8}{sum(x[3]['tokens'] for x in r):>9}{sum(x[4] for x in r) / len(r):>10.1f}"
              f"   {' '.join(f'{i}:{p}' for i, a, p, *_ in r if a != 'juste')}", flush=True)


def demander(client: list[str]) -> None:
    c = comprendre(client, lambda m, s: appeler_mesure(m, s, longueur=4000)[0])
    print("Compris :", {k: v for k, v in vars(c).items() if v})
    for ref in chercher(c):
        print(" ", fiche(ref), *(f"— à {c.ville} dès le {disponibilites(ref, c.ville, c.taille)[0][0]}" for _ in [0] if c.ville))
    if not chercher(c):
        print("Rien ne respecte tout. En renonçant à une seule exigence :")
        for critere, refs in compromis(c).items():
            print(f"  {critere} : {' | '.join(fiche(r) for r in refs)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["demander"]:
        demander(sys.argv[2:])
    else:
        evaluer(sys.argv[1] if len(sys.argv) > 1 else "test")
