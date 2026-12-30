"""Lancé par le Python d'OpenKB, qui reste ouvert : il met longtemps à démarrer. Une question JSON par ligne, une réponse par ligne."""

import asyncio
import json
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.pop(0)  # sinon « openkb » désignerait le fichier openkb.py de ce dossier
    from openkb.agent.query import run_query
    from openkb.cli import _setup_llm_key
    from openkb.config import load_config

    for ligne in sys.stdin:
        q = json.loads(ligne)
        base = Path(q["base"])
        os.environ["OPENAI_API_BASE"] = os.environ["OPENAI_BASE_URL"] = q["adresse"]
        _setup_llm_key(base)
        try:
            modele = load_config(base / ".openkb" / "config.yaml")["model"]
            texte = asyncio.run(run_query(q["question"], base, modele))
        except Exception as e:  # noqa: BLE001, une question ratée ne doit pas arrêter les suivantes
            texte = f"[erreur] {type(e).__name__}: {e}"
        print("REPONSE " + json.dumps(texte), flush=True)
