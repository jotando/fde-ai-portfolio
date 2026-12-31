"""python -m p10_cartographie_si [carte | impact CODE | vue | lire [mise_au_point|test]]"""

import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from commun.llm import appeler_llm, modele

from .carte import DONNEES, charger, ecarts, impact, indicateurs, mermaid
from .lecture import lire, par_mots_cles

AUJOURDHUI = date(2026, 12, 31)


def noter(attendus: list[dict], trouvees: list) -> Counter:
    voulus = {(a["action"], a["de"], a["vers"], a["mode"]) for a in attendus}
    obtenus = {(p.action, p.de, p.vers, "inconnu" if p.action == "suppression" else p.mode) for p in trouvees}
    return Counter(justes=len(voulus & obtenus), manques=len(voulus - obtenus), faux=len(obtenus - voulus),
                   documents=int(voulus == obtenus))


def evaluer(lot: str) -> None:
    carte = charger()
    cas = json.loads((DONNEES / f"{lot}.json").read_text(encoding="utf-8"))
    debut = time.perf_counter()
    with ThreadPoolExecutor(int(os.getenv("PARALLELE", "4"))) as taches:
        lectures = list(taches.map(lambda c: lire(c["texte"], carte, appeler_llm), cas))
    duree = time.perf_counter() - debut
    mots, ia, sans_controle = Counter(), Counter(), Counter()
    for c, (gardees, rejetees) in zip(cas, lectures, strict=True):
        mots += noter(c["attendu"], par_mots_cles(c["texte"], carte))
        note = noter(c["attendu"], gardees)
        ia += note
        sans_controle += noter(c["attendu"], [*gardees, *(p for p, _ in rejetees)])
        for p, motif in rejetees:
            print(f"  {c['id']} rejeté ({motif}) : {p.action} {p.de} → {p.vers}")
        if not note["documents"]:
            print(f"  {c['id']} ERREUR : {[(p.action, p.de, p.vers, p.mode) for p in gardees]}")
    total = sum(len(c["attendu"]) for c in cas)
    for nom, n in (("Mots-clés", mots), (f"{modele()}, sans contrôle", sans_controle), (f"{modele()}, avec contrôle", ia)):
        print(f"{nom:58} {n['justes']}/{total} changements trouvés, {n['faux']} faux, "
              f"{n['documents']}/{len(cas)} documents sans erreur")
    print(f"{duree:.0f} s")


def montrer() -> None:
    carte = charger()
    for nom, valeur in indicateurs(carte, AUJOURDHUI).items():
        print(f"{nom:20} {valeur if isinstance(valeur, int) else f'{valeur:.0%}'}")
    print()
    for regle, objet, explication in ecarts(carte, AUJOURDHUI):
        print(f"{regle:30} {objet:18} {explication}")


def main() -> None:
    commande, *reste = sys.argv[1:] or ["carte"]
    if commande == "impact":
        carte = charger()
        for code, chemin in impact(carte, reste[0]).items():
            x = carte.applications[code]
            print(f"{code:9} criticité {x.criticite}  {x.responsable or 'SANS RESPONSABLE':18} {' → '.join(chemin)}")
    elif commande == "vue":
        print(mermaid(charger()))
    elif commande == "lire":
        evaluer(reste[0] if reste else "test")
    else:
        montrer()


if __name__ == "__main__":
    main()
