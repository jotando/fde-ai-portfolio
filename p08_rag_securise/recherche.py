"""Recherche des passages : par mots (BM25), par sens (vecteurs), ou les deux."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from typing import TYPE_CHECKING

from .droits import Passage

if TYPE_CHECKING:
    import numpy as np

VIDES = frozenset(re.findall(r"\w+", "a au aux avec ce ces cette d dans de des du elle en est et il ils j je l la le les leur m ma mon n ne nous on ou "
            "par pas pour qu que quel quelle quelles quels qui quoi s sa se si son sur un une y combien comment faut faire "
            "doit dois sont ont sera peut ai as"))

Chercheur = Callable[[str, list[Passage], int], list[Passage]]


def normaliser(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower()) if unicodedata.category(c) != "Mn")


def mots(texte: str) -> list[str]:
    """Mots sans accents, réduits à six lettres : « serrage » et « serrer » restent proches."""
    return [m[:6] for m in re.findall(r"[a-z0-9]+", normaliser(texte)) if m not in VIDES]


def bm25(question: str, passages: list[Passage], k: int = 4) -> list[Passage]:
    """Les statistiques sont calculées sur les seuls passages reçus : rien ne transpire des documents interdits."""
    if not passages:
        return []
    sacs = [Counter(mots(f"{p.titre} {p.section} {p.texte}")) for p in passages]
    longueur = sum(s.total() for s in sacs) / len(sacs)
    presence = Counter(m for s in sacs for m in s)

    def score(sac: Counter) -> float:
        total = 0.0
        for m in set(mots(question)):
            idf = math.log(1 + (len(sacs) - presence[m] + 0.5) / (presence[m] + 0.5))
            total += idf * sac[m] * 2.5 / (sac[m] + 1.5 * (0.25 + 0.75 * sac.total() / longueur))
        return total
    notes = sorted(((score(s), i) for i, s in enumerate(sacs)), key=lambda n: (-n[0], n[1]))
    return [passages[i] for note, i in notes[:k] if note > 0]


def vecteurs(index: dict[str, np.ndarray]) -> Chercheur:
    """Compare le sens. « index » contient un vecteur normé par passage et par question."""
    def chercher(question: str, passages: list[Passage], k: int = 4) -> list[Passage]:
        return sorted(passages, key=lambda p: -float(index[p.id] @ index[question]))[:k]
    return chercher


def fusion(*chercheurs: Chercheur) -> Chercheur:
    """Additionne les rangs : un passage bien classé par les deux méthodes passe devant."""
    def chercher(question: str, passages: list[Passage], k: int = 4) -> list[Passage]:
        points: Counter = Counter()
        for c in chercheurs:
            for rang, p in enumerate(c(question, passages, 10)):
                points[p] += 1 / (60 + rang)
        return [p for p, _ in points.most_common(k)]
    return chercher
