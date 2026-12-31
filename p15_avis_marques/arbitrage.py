"""Des avis à la décision : quelle marque satisfait le moins ses clients ? Et le sait-on vraiment ?"""

import math
from collections.abc import Callable
from dataclasses import dataclass

from .marche import CANAUX, MARQUES, Avis, Marche

# Un avis devient 1 (satisfait), 0 (mécontent), ou None (hors sujet, à écarter)
Lecteur = Callable[[Avis], int | None]


@dataclass(frozen=True)
class Mesure:
    satisfaction: float
    erreur: float       # erreur type : l'incertitude due au nombre d'avis


def etoiles(a: Avis) -> int:
    return int(a.etoiles >= 4)


def par_lecture(lectures: dict[str, dict], ecarter: bool = True) -> Lecteur:
    """Se sert du texte lu par le modèle ou par des mots-clés, et écarte ce qui vise le transporteur."""
    def lire(a: Avis) -> int | None:
        r = lectures[a.phrase]
        return None if ecarter and r["theme"] == "livraison" else int(r["satisfait"])
    return lire


def mesurer_brut(marche: Marche, marque: str, lecteur: Lecteur) -> Mesure:
    v = [n for a in marche.avis if a.marque == marque and (n := lecteur(a)) is not None]
    p = sum(v) / len(v)
    return Mesure(p, math.sqrt(p * (1 - p) / len(v)))


def mesurer_corrige(marche: Marche, marque: str, lecteur: Lecteur) -> Mesure:
    """Un avis par personne, puis chaque canal pèse selon ses ventes et non selon son bavardage."""
    par_auteur = {a.auteur: a for a in marche.avis if a.marque == marque}
    total = variance = 0.0
    for canal in CANAUX:
        v = [n for a in par_auteur.values() if a.canal == canal and (n := lecteur(a)) is not None]
        p = (sum(v) + 1) / (len(v) + 2)     # évite une certitude absolue quand il y a très peu d'avis
        part = marche.parts[marque][canal]
        total += part * p
        variance += part ** 2 * p * (1 - p) / (len(v) + 2)
    return Mesure(total, math.sqrt(variance))


def derniere(marche: Marche, lecteur: Lecteur, mesurer=mesurer_corrige, prudence: float = 0.0) -> str | None:
    """La marque la moins appréciée, ou None si l'écart avec la suivante peut venir du hasard.

    prudence : nombre d'erreurs types exigées entre les deux dernières (1,64 : environ 5 % de chances de se tromper d'ordre).
    """
    m = {marque: mesurer(marche, marque, lecteur) for marque in MARQUES}
    a, b = sorted(MARQUES, key=lambda x: m[x].satisfaction)[:2]
    ecart = m[b].satisfaction - m[a].satisfaction
    return a if ecart > prudence * math.hypot(m[a].erreur, m[b].erreur) or not prudence else None
