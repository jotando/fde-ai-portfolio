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
    return appeler_mesure(messages, schema, nom)[0]


def appeler_mesure(messages: list[dict], schema: dict, nom: str | None = None, base: str | None = None,
                   cle: str | None = None, reflexion: str | None = None, delai: float = 600, longueur: int = 1500) -> tuple[dict, dict]:
    """Comme appeler_llm, avec les tokens consommés.

    Une autre adresse peut être visée (modèle du site, par exemple). reflexion="none" demande une réponse directe.
    """
    corps = {
        "model": nom or modele(),
        "messages": messages,
        "temperature": 0,
        "seed": 42,
        "max_tokens": longueur,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "reponse", "strict": True, "schema": schema},
        },
    }
    if reflexion:
        corps["reasoning_effort"] = reflexion
    requete = urllib.request.Request(
        (base or os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")).rstrip("/") + "/chat/completions",
        data=json.dumps(corps).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {cle or os.getenv('LLM_API_KEY', 'local')}",
        },
    )
    with urllib.request.urlopen(requete, timeout=delai) as reponse:
        corps = json.load(reponse)
    usage = corps.get("usage") or {}
    return (json.loads(corps["choices"][0]["message"].get("content") or ""),
            {"entree": usage.get("prompt_tokens", 0), "sortie": usage.get("completion_tokens", 0)})
