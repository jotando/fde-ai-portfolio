"""Deux ans de déclarations de sinistres auto fictives, avec les deux ennuis classiques : le monde change, et un fichier se casse."""

import numpy as np

VARIABLES = ["montant_estime", "kilometrage", "age_vehicule", "electrique", "blesse", "tiers_implique"]
KM = VARIABLES.index("kilometrage")
PAR_MOIS = 2000
MOIS = 24
DEBUT_DERIVE, FIN_DERIVE = 6, 14  # les véhicules électriques se répandent, et deviennent plus longs à expertiser
INCIDENT = (17, 18)  # le partenaire envoie le kilométrage en mètres, sans prévenir


def generer(mois: int, hasard: np.random.Generator, n: int = PAR_MOIS) -> tuple[np.ndarray, np.ndarray]:
    """(ce que reçoit le modèle, le dossier était-il vraiment complexe ?)"""
    avance = float(np.clip((mois - DEBUT_DERIVE) / (FIN_DERIVE - DEBUT_DERIVE), 0, 1))
    montant = hasard.lognormal(7.4, 0.7, n)
    age = hasard.gamma(2.5, 3, n)
    km = np.clip(age * hasard.normal(13000, 4000, n), 100, None)
    electrique = (hasard.random(n) < 0.08 + 0.37 * avance).astype(float)
    age = np.where(electrique == 1, age * 0.5, age)
    blesse = (hasard.random(n) < 0.08).astype(float)
    tiers = (hasard.random(n) < 0.55).astype(float)
    z = (-4.2 + 1.1 * (np.log(montant) - 7.4) + 2.6 * blesse + 0.5 * tiers + 1.6 * (km > 150_000) * (montant > 1500)
         + electrique * (-0.6 + 3.2 * avance + 0.9 * (montant > 2000)) + 0.6)
    complexe = hasard.random(n) < 1 / (1 + np.exp(-z))
    x = np.column_stack([montant, km, age, electrique, blesse, tiers])
    if INCIDENT[0] <= mois <= INCIDENT[1]:
        x[:, KM] *= 1000
    return x, complexe.astype(int)
