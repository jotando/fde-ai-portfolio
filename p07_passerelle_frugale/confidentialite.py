"""Ce qui a le droit de sortir du site. Décidé par le code, jamais par un modèle."""

import re
import unicodedata

PROGRAMMES_SENSIBLES = ("SENTINELLE", "FALCO")
MENTIONS = ("diffusion restreinte", "confidentiel defense", "secret defense", "militaire")

_MASQUES = [
    (re.compile(r"\bM\d{4,6}\b"), "[MATRICULE]"),
    (re.compile(r"\b0\d(?:[ .-]?\d{2}){4}\b"), "[TELEPHONE]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[EMAIL]"),
    (re.compile(r"\b(M\.|Mme|Mlle)\s+[A-ZÉÈ][\wéèêàîïôç-]+"), r"\1 [NOM]"),
]


def normaliser(texte: str) -> str:
    """Minuscules sans accents, pour que « Sentinelle » et « SENTINELLE » soient traités pareil."""
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if unicodedata.category(c) != "Mn")


def motif_sensible(programme: str, texte: str) -> str | None:
    """Raison de garder la demande sur le site, ou None. Le texte compte autant que l'étiquette."""
    if programme.upper() in PROGRAMMES_SENSIBLES:
        return f"programme {programme.upper()}"
    contenu = normaliser(texte)
    for mot in (*map(normaliser, PROGRAMMES_SENSIBLES), *MENTIONS):
        if mot in contenu:
            return f"mention « {mot} »"
    return None


def masquer(texte: str) -> str:
    """Retire les données personnelles. Appliqué à toute demande, même pour le modèle du site."""
    for motif, remplacement in _MASQUES:
        texte = motif.sub(remplacement, texte)
    return texte
