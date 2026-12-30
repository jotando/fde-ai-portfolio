"""Client minimal pour toute API compatible OpenAI (Ollama, vLLM, Scaleway, Mistral...).

Changer de fournisseur = changer trois variables d'environnement, pas le code :
LLM_BASE_URL, LLM_MODEL, LLM_API_KEY (ou le fichier .env, voir .env.example).
Par défaut, tout reste en local avec Ollama.
"""

import json
import os
import urllib.request
from collections.abc import Callable
from pathlib import Path

# Un « LLM » est une fonction (messages, schéma JSON) -> dict. Les tests en injectent un faux.
LLM = Callable[[list[dict], dict], dict]


def charger_env(fichier: Path = Path(__file__).parent.parent / ".env") -> None:
    """Lit le fichier .env sans écraser les variables déjà définies."""
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
            nom, egal, valeur = ligne.strip().partition("=")
            if egal and not nom.startswith("#"):
                os.environ.setdefault(nom.strip(), valeur.strip().strip("\"'"))


charger_env()


def modele() -> str:
    return os.getenv("LLM_MODEL", "qwen2.5-coder:latest")


def appeler_llm(messages: list[dict], schema: dict, nom: str | None = None) -> dict:
    """Appelle le modèle en imposant un schéma JSON à la réponse."""
    corps = {
        "model": nom or modele(),
        "messages": messages,
        "temperature": 0,
        "seed": 42,
        "max_tokens": 1500,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "reponse", "strict": True, "schema": schema},
        },
    }
    requete = urllib.request.Request(
        os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/") + "/chat/completions",
        data=json.dumps(corps).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.getenv('LLM_API_KEY', 'local')}",
        },
    )
    with urllib.request.urlopen(requete, timeout=600) as reponse:
        contenu = json.load(reponse)["choices"][0]["message"]["content"]
    return json.loads(contenu)
