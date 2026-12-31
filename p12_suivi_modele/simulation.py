"""Rejoue deux ans de déclarations : toutes les politiques reçoivent exactement les mêmes dossiers."""

import numpy as np

from .donnees import MOIS, generer
from .suivi import FENETRE, RETARD, Suivi, cout, entrainer, regle

POLITIQUES = ["regle", "fige", "aveugle", "controle"]


def simuler(graine: int) -> tuple[dict[str, list[float]], dict[str, int], list[dict]]:
    hasard = np.random.default_rng(graine)
    passe = [generer(-m, hasard) for m in range(FENETRE + RETARD, 0, -1)]
    x0, y0 = map(np.concatenate, zip(*passe[:FENETRE], strict=True))
    depart = entrainer(x0, y0)
    suivis = {p: Suivi(p, depart, x0, list(passe)) for p in POLITIQUES[1:]}
    couts: dict[str, list[float]] = {p: [] for p in POLITIQUES}
    for mois in range(MOIS):
        x, y = generer(mois, hasard)
        couts["regle"].append(cout(regle(x), y))
        for p, s in suivis.items():
            couts[p].append(cout(s.recevoir(mois, x), y))
            s.apprendre(mois, y)
    return couts, {p: s.versions for p, s in suivis.items()}, suivis["controle"].journal
