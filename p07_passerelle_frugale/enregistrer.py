"""Fait répondre un modèle à toutes les demandes et garde ses réponses.

Les politiques d'aiguillage sont ensuite comparées sur ces mêmes réponses, sans rappeler les modèles.
"""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from commun.llm import appeler_mesure

from .confidentialite import masquer
from .selection import fichier
from .tri import SCHEMA, charger, messages


def enregistrer(modele: str, lot: str, local: bool = False, prefixe: str = "", paralleles: int = 6) -> Path:
    base = os.getenv("LLM_LOCAL_URL", "http://localhost:11434/v1") if local else None

    def repondre(d: dict) -> dict:
        debut, erreur = time.perf_counter(), ""
        for essai in range(3):
            try:
                # Sur le processeur d'un site, un modèle qui réfléchit avant de répondre met plus d'une minute.
                reponse, usage = appeler_mesure(messages(masquer(d["texte"])), SCHEMA, prefixe + modele, base,
                                                "local" if local else None, "none" if local else None)
                return {"id": d["id"], "service": reponse["service"], "arret": reponse["arret"], **usage,
                        "secondes": round(time.perf_counter() - debut, 2)}
            except (OSError, ValueError, KeyError) as e:
                erreur = type(e).__name__
                time.sleep(2**essai)
        return {"id": d["id"], "erreur": erreur, "entree": 0, "sortie": 0, "secondes": round(time.perf_counter() - debut, 2)}

    with ThreadPoolExecutor(1 if local else paralleles) as pool:
        lignes = list(pool.map(repondre, charger(lot)))
    chemin = fichier(modele, lot)
    chemin.parent.mkdir(exist_ok=True)
    chemin.write_text(json.dumps(lignes, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    return chemin
