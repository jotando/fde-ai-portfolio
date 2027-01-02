"""Place les lots dans le temps, semaine par semaine, sans dépasser les équipes disponibles."""

import numpy as np

from .devis import OBJECTIF, Experience, simuler_charges
from .monde import Offre

JOURS = 5


def durees(offre: Offre, charge: np.ndarray) -> np.ndarray:
    return np.ceil(charge / (offre.personnes * JOURS) - 1e-9).astype(int)


def chemin_critique(offre: Offre, duree: np.ndarray) -> int:
    """Délai si les équipes étaient illimitées."""
    fin = np.zeros(len(duree), int)
    for i, avant in enumerate(offre.apres):
        fin[i] = max((fin[p] for p in avant), default=0) + duree[i]
    return int(fin.max())


def planifier(offre: Offre, duree: np.ndarray, disponibles: np.ndarray | None = None) -> np.ndarray:
    """Semaine de début de chaque lot. Le lot qui retient le plus de travail derrière lui passe d'abord."""
    libres = offre.disponibles if disponibles is None else disponibles
    n = len(duree)
    suite = duree.copy()
    for i in range(n - 1, -1, -1):
        for p in offre.apres[i]:
            suite[p] = max(suite[p], duree[p] + suite[i])
    occupe = np.zeros((len(libres), int(duree.sum()) + 1), int)
    debut = np.full(n, -1)
    restants = set(range(n))
    while restants:
        prets = [i for i in restants if all(debut[p] >= 0 for p in offre.apres[i])]
        i = max(prets, key=lambda k: (suite[k], -k))
        t = max((debut[p] + duree[p] for p in offre.apres[i]), default=0)
        ligne, limite = occupe[offre.equipe[i]], libres[offre.equipe[i]] - offre.personnes[i]
        while (ligne[t:t + duree[i]] > limite).any():
            t += 1
        debut[i] = t
        ligne[t:t + duree[i]] += offre.personnes[i]
        restants.remove(i)
    return debut


def delai(offre: Offre, charge: np.ndarray, disponibles: np.ndarray | None = None) -> int:
    d = durees(offre, charge)
    return int((planifier(offre, d, disponibles) + d).max())


def annoncer(offre: Offre, e: Experience, hasard: np.random.Generator, tirages: int = 300) -> dict[str, int]:
    """Trois façons d'annoncer un délai, en semaines."""
    probable = offre.charge[:, 1]
    return {"sans_charge": chemin_critique(offre, durees(offre, probable)),
            "avec_charge": delai(offre, probable),
            "avec_charge_et_risque": int(np.ceil(np.quantile(
                [delai(offre, c) for c in simuler_charges(offre, e, hasard, tirages)], OBJECTIF)))}


def renforts(offre: Offre, e: Experience, graine: int, tirages: int = 300) -> list[int]:
    """Semaines gagnées, sur le délai à tenir huit fois sur dix, avec une personne de plus dans chaque équipe.

    Les lots gardent leur taille : une personne de plus ne sert que si elle permet d'en mener deux en même temps.
    """
    charges = simuler_charges(offre, e, np.random.default_rng(graine), tirages)
    base = np.quantile([delai(offre, c) for c in charges], OBJECTIF)
    gains = []
    for k in range(len(offre.disponibles)):
        plus = offre.disponibles.copy()
        plus[k] += 1
        gains.append(round(float(base - np.quantile([delai(offre, c, plus) for c in charges], OBJECTIF))))
    return gains
