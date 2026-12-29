"""Évalue la qualification : uv run python -m p04_genai_appels_offres [mise_au_point|test]"""

import json
import sys
import time
from datetime import date
from pathlib import Path

from commun.llm import appeler_llm, modele

from .qualification import CHAMPS, decider, extraire

AVIS = Path(__file__).parent / "donnees" / "avis.json"
AUJOURD_HUI = date(2026, 2, 2)  # date figée : les avis fictifs restent valables


def main() -> None:
    lot = sys.argv[1] if len(sys.argv) > 1 else "test"
    avis = [a for a in json.loads(AVIS.read_text(encoding="utf-8")) if a["lot"] == lot]
    champs_justes = decisions_justes = 0
    debut = time.perf_counter()
    for a in avis:
        valeurs, rejets = extraire(a["texte"], appeler_llm)
        decision, raisons = decider(valeurs, rejets, AUJOURD_HUI)
        erreurs = [n for n in CHAMPS if (sorted(valeurs[n]) if n == "certifications" else valeurs[n]) != a["attendu"][n]]
        champs_justes += len(CHAMPS) - len(erreurs)
        decisions_justes += decision == a["decision"]
        print(f"{a['id']}  {decision:<12} (attendu {a['decision']})  {' '.join(raisons)}")
        for nom in erreurs:
            print(f"       {nom} : obtenu {valeurs[nom]}, attendu {a['attendu'][nom]}"
                  + (" [rejeté par le contrôle]" if nom in rejets else ""), flush=True)
    duree = (time.perf_counter() - debut) / len(avis)
    print(f"\n{modele()}, lot {lot} : {champs_justes}/{len(avis) * len(CHAMPS)} champs justes, "
          f"{decisions_justes}/{len(avis)} décisions justes, {duree:.0f} s par avis")


if __name__ == "__main__":
    main()
