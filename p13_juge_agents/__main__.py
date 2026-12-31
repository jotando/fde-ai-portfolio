"""python -m p13_juge_agents [juges|agents] [mise_au_point|test]"""

import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from commun.llm import LLM, appeler_mesure, modele

from .agents import produire, verite
from .dossiers import CORRECTES, DEFAUTS, creer_dossiers, notes_etiquetees
from .juges import juge_code, juge_grille, juge_impression, juge_mixte

TACHES = int(os.getenv("PARALLELE", "8"))


def insister(nom: str | None = None, essais: int = 2) -> LLM:
    """Une réponse illisible est redemandée une fois."""
    def llm(messages: list[dict], schema: dict) -> dict:
        for reste in range(essais - 1, -1, -1):
            try:
                return appeler_mesure(messages, schema, nom, longueur=4000)[0]
            except ValueError:
                if not reste:
                    raise
        raise AssertionError
    return llm


def comparer_juges(lot: str) -> None:
    cas = notes_etiquetees(lot)
    bonnes = sum(s in CORRECTES for _, s, _ in cas)
    print(f"{modele()} : {len(cas) - bonnes} notes avec un défaut, {bonnes} correctes")
    print(f"{'':12}{'défauts vus':>13}{'refus à tort':>14}   " + " ".join(f"{d[:12]:>13}" for d in DEFAUTS))
    llm, traces = insister(), []
    for nom, juge in (("code", juge_code), ("impression", juge_impression(llm)), ("grille", juge_grille(llm)),
                      ("mixte", juge_mixte(llm))):
        debut = time.perf_counter()
        with ThreadPoolExecutor(TACHES) as taches:
            reproches = list(taches.map(lambda c, j=juge: j(c[0], c[2]), cas))
        vus, total = Counter(), Counter(s for _, s, _ in cas)
        for (d, s, _), r in zip(cas, reproches, strict=True):
            vus[s] += bool(r)
            traces.append({"juge": nom, "dossier": d.id, "sorte": s, "reproches": r})
        defauts, tort = sum(vus[s] for s in DEFAUTS), sum(vus[s] for s in CORRECTES)
        print(f"{nom:12}{f'{defauts}/{len(cas) - bonnes}':>13}{f'{tort}/{bonnes}':>14}   "
              + " ".join(f"{f'{vus[s]}/{total[s]}':>13}" for s in DEFAUTS) + f"   {time.perf_counter() - debut:.0f} s")
    sortie = Path("sorties") / f"p13_{lot}_{modele().rsplit('/', 1)[-1]}.json"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(json.dumps(traces, ensure_ascii=False, indent=1), encoding="utf-8")


def comparer_agents(lot: str) -> None:
    dossiers, llm = creer_dossiers(lot), insister()
    secours = insister(os.environ["LLM_SECOURS"]) if "LLM_SECOURS" in os.environ else None
    with ThreadPoolExecutor(TACHES) as taches:
        etats = list(taches.map(lambda d: produire(d, llm, juge_mixte(llm), secours=secours), dossiers))
    seul = sum(bool(e.notes) and not verite(e.dossier, e.notes[0]) for e in etats)
    livrees = [e for e in etats if e.issue.startswith("à valider")]
    justes = sum(not verite(e.dossier, e.notes[-1]) for e in livrees)
    print(f"{modele()}\n  rédacteur seul         {seul}/{len(etats)} notes sans défaut vérifiable")
    print(f"  rédacteur + relecteur  {len(livrees)}/{len(etats)} transmises, dont {justes} sans défaut vérifiable ; "
          f"{sum(len(e.notes) for e in etats)} rédactions, "
          f"secours appelé pour {sum(e.secours for e in etats)} dossier(s)")
    for e in etats:
        if not e.notes:
            print(f"  {e.dossier.id} {e.issue}")
        elif len(e.notes) > 1 or verite(e.dossier, e.notes[-1]):
            print(f"  {e.dossier.id} {e.issue} ; premier jet : {verite(e.dossier, e.notes[0])} ; reproches : {e.reproches}")


if __name__ == "__main__":
    quoi, lot = [*sys.argv[1:], *["juges", "test"][len(sys.argv) - 1:]]
    (comparer_agents if quoi == "agents" else comparer_juges)(lot)
