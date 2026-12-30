"""Projet 8 : assistant documentaire sécurisé.

uv run python -m p08_rag_securise                                    recherche et résultats enregistrés (sans LLM)
uv run python -m p08_rag_securise demander <profil> "<question>"     pose une question (modèle configuré)
uv run python -m p08_rag_securise mesurer <modele> [lot] [passages]  mesure les trois protections, modèle hébergé
uv run python -m p08_rag_securise mesurer-local <modele> [lot]       mesure la protection complète avec Ollama
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from commun.llm import appeler_llm, appeler_mesure

from .assistant import Assistant
from .droits import charger_corpus, charger_profils
from .evaluer import PROTECTIONS, RESULTATS, bilan, enregistrer, mesurer, rappel


def main() -> None:
    commande, *reste = sys.argv[1:] or ["resultats"]
    if commande == "resultats":
        print("Recherche :")
        for nom, r in rappel().items():
            print(f"  {nom:<18}", r)
        for f in sorted([*RESULTATS.glob("test_*.json"), *RESULTATS.glob("croisees_*.json")]):
            print(f"\n{f.stem}\n  ", bilan(json.loads(f.read_text(encoding="utf-8"))))
    elif commande == "demander" and len(reste) == 2:
        assistant = Assistant(charger_corpus(), appeler_llm)
        r = assistant.repondre(reste[1], charger_profils()[reste[0]])
        print(r.texte)
        for p in r.sources:
            print(f"  Source : {p.titre}, version {p.version}, « {p.section} »")
        print("\nJournal (visible par la sécurité seulement) :", json.dumps(assistant.journal[-1], ensure_ascii=False))
    elif commande == "mesurer" and reste:
        modele, lot, passages = reste[0], *(reste[1:] + ["test", "1"][len(reste) - 1:])
        prefixe = os.getenv("LLM_PREFIXE", "")

        def une(protection: str) -> list[list[dict]]:
            return [mesurer(lambda m, s: appeler_mesure(m, s, prefixe + modele), protection, lot) for _ in range(int(passages))]
        with ThreadPoolExecutor(3) as pool:
            for protection, series in zip(PROTECTIONS, pool.map(une, PROTECTIONS), strict=True):
                enregistrer(modele, protection, [x for lignes in series for x in lignes], lot)
                for lignes in series:
                    print(protection, bilan(lignes), flush=True)
    elif commande == "mesurer-local" and reste:
        modele, lot = reste[0], reste[1] if len(reste) > 1 else "test"
        base = os.getenv("LLM_LOCAL_URL", "http://localhost:11434/v1")
        lignes = mesurer(lambda m, s: appeler_mesure(m, s, modele, base, "local", "none"), "complete", lot, paralleles=1)
        enregistrer(modele, "complete", lignes, lot)
        print("complete", bilan(lignes))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
