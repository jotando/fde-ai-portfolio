"""Cinq façons de chiffrer une offre. Chacune annonce un coût que l'on veut tenir huit fois sur dix."""

from dataclasses import dataclass

import numpy as np

from .monde import CATEGORIES, Offre, cout_reel

OBJECTIF = 0.8
TIRAGES = 2000
METHODES = ["valeur_unique", "forfait", "bareme", "simulation_naive", "simulation_calee"]
Passe = list[tuple[Offre, np.ndarray, np.ndarray]]  # offre, charge réelle, risques survenus


@dataclass(frozen=True)
class Experience:
    """Ce que les projets passés apprennent."""

    forfait: float
    coefficients: np.ndarray  # charge réelle / charge probable, par catégorie
    marge_bareme: float
    mediane: np.ndarray  # en logarithme
    ecart: np.ndarray
    commun: float
    oubli: float


def apprendre(passe: Passe) -> Experience:
    categorie = np.concatenate([o.categorie for o, _, _ in passe])
    ratio = np.concatenate([charge / o.charge[:, 1] for o, charge, _ in passe])
    projet = np.concatenate([np.full(len(o.categorie), i) for i, (o, _, _) in enumerate(passe)])
    log = np.log(ratio)
    groupes = [categorie == c for c in range(len(CATEGORIES))]
    coefficients = np.array([ratio[g].mean() for g in groupes])
    mediane = np.array([log[g].mean() for g in groupes])
    residu = log - mediane[categorie]
    total = np.array([residu[g].std(ddof=1) for g in groupes])
    # Deux lots d'un même projet se ressemblent : leur covariance mesure la dérive commune.
    produits, paires = 0.0, 0
    for i in range(len(passe)):
        r = residu[projet == i]
        produits += (r.sum() ** 2 - (r ** 2).sum()) / 2
        paires += len(r) * (len(r) - 1) // 2
    commun = float(np.sqrt(max(produits / paires, 0)))
    reels = np.array([cout_reel(*p) for p in passe])
    oubli = sum(s.sum() for _, _, s in passe) / sum(o.probabilite.sum() for o, _, _ in passe)
    seul = np.array([o.probable.sum() for o, _, _ in passe])
    avec = np.array([_bareme(o, coefficients, oubli) for o, _, _ in passe])
    return Experience(float(np.quantile(reels / seul, OBJECTIF)), coefficients, float(np.quantile(reels / avec, OBJECTIF)),
                      mediane, np.sqrt(np.maximum(total ** 2 - commun ** 2, 0)), commun, float(oubli))


def _bareme(offre: Offre, coefficients: np.ndarray, oubli: float) -> float:
    return float(offre.probable @ coefficients[offre.categorie] + oubli * offre.probabilite @ offre.impact)


def simuler_charges(offre: Offre, e: Experience, hasard: np.random.Generator, tirages: int = TIRAGES) -> np.ndarray:
    """Charges possibles d'après le passé : (tirages, lots)."""
    c = offre.categorie
    commun = hasard.normal(0, e.commun, (tirages, 1))
    return offre.charge[:, 1] * np.exp(e.mediane[c] + commun + hasard.normal(0, 1, (tirages, len(c))) * e.ecart[c])


def simuler_couts(offre: Offre, e: Experience, hasard: np.random.Generator, tirages: int = TIRAGES) -> np.ndarray:
    survenus = hasard.random((tirages, len(offre.probabilite))) < offre.probabilite * e.oubli
    return simuler_charges(offre, e, hasard, tirages) @ offre.cout_jour + survenus @ offre.impact


def chiffrer(methode: str, offre: Offre, e: Experience, hasard: np.random.Generator) -> float:
    if methode == "valeur_unique":
        return float(offre.probable.sum())
    if methode == "forfait":
        return e.forfait * float(offre.probable.sum())
    if methode == "bareme":
        return e.marge_bareme * _bareme(offre, e.coefficients, e.oubli)
    if methode == "simulation_naive":  # celle des tableurs : on croit les estimations, et chaque lot est indépendant
        charges = hasard.triangular(*offre.charge.T, (TIRAGES, len(offre.categorie)))
        survenus = hasard.random((TIRAGES, len(offre.probabilite))) < offre.probabilite
        return float(np.quantile(charges @ offre.cout_jour + survenus @ offre.impact, OBJECTIF))
    if methode == "simulation_calee":
        return float(np.quantile(simuler_couts(offre, e, hasard), OBJECTIF))
    raise ValueError(methode)
