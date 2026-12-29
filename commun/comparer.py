"""Compare des modèles sur les projets 4 et 5.

uv run python -m commun.comparer                     liste les modèles du fournisseur
uv run python -m commun.comparer modele_a modele_b   les évalue sur le lot de test
"""

import json
import os
import subprocess
import sys
import urllib.request

from .llm import charger_env

PROJETS = ["p04_genai_appels_offres", "p05_agent_litiges"]


def lister() -> list[str]:
    base = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
    requete = urllib.request.Request(
        f"{base}/models", headers={"Authorization": f"Bearer {os.getenv('LLM_API_KEY', 'local')}"})
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        return sorted(m["id"] for m in json.load(reponse)["data"])


def main() -> None:
    charger_env()
    if len(sys.argv) == 1:
        print("\n".join(lister()))
        return
    for nom in sys.argv[1:]:
        for projet in PROJETS:
            execution = subprocess.run(
                [sys.executable, "-m", projet, "test"], check=False, capture_output=True, text=True, encoding="utf-8",
                env={**os.environ, "LLM_MODEL": nom, "PYTHONUTF8": "1"})
            lignes = (execution.stdout if execution.returncode == 0 else execution.stderr).strip().splitlines()
            print(f"{projet} : {lignes[-1]}", flush=True)


if __name__ == "__main__":
    main()
