"""Prospects e-commerçants fictifs. La signature dépend de facteurs croisés et d'une part de hasard."""

import numpy as np
import pandas as pd

SECTEURS = ["ameublement", "electromenager", "mode", "sport", "bricolage", "beaute"]
PLATEFORMES = ["module_disponible", "developpement_specifique"]
NUMERIQUES = ["panier_moyen", "ca_en_ligne_k", "croissance", "taux_abandon", "visites_site_offre"]
CATEGORIELLES = ["secteur", "plateforme"]
BINAIRES = ["paiement_fractionne_concurrent"]
VARIABLES = NUMERIQUES + CATEGORIELLES + BINAIRES


def generer(n: int = 6000, graine: int = 11) -> pd.DataFrame:
    alea = np.random.default_rng(graine)
    secteur = alea.choice(SECTEURS, n)
    base = pd.Series(secteur).map(
        {"ameublement": 420, "electromenager": 350, "mode": 75,
         "sport": 110, "bricolage": 160, "beaute": 50}
    ).to_numpy()
    df = pd.DataFrame({
        "date_contact": pd.date_range("2024-01-01", "2025-12-31", periods=n),
        "secteur": secteur,
        "plateforme": alea.choice(PLATEFORMES, n, p=[0.65, 0.35]),
        "panier_moyen": (base * alea.lognormal(0, 0.45, n)).round(0),
        "ca_en_ligne_k": alea.lognormal(6.5, 1.1, n).round(0),
        "croissance": alea.normal(0.08, 0.18, n).round(3),
        "taux_abandon": alea.beta(14, 6, n).round(3),
        "visites_site_offre": alea.poisson(1.2, n),
        "paiement_fractionne_concurrent": alea.random(n) < 0.35,
    })
    # Le paiement fractionné intéresse surtout les paniers moyens à élevés, pas les extrêmes.
    interet_panier = np.exp(-((np.log(df["panier_moyen"]) - np.log(300)) ** 2) / 0.8)
    logit = (
        -4.6
        + 2.4 * interet_panier
        + 1.3 * interet_panier * (df["plateforme"] == "module_disponible")
        + 0.45 * df["visites_site_offre"].clip(upper=4)
        + 3.0 * (df["taux_abandon"] - 0.7)
        + 1.0 * df["croissance"]
        - 1.4 * df["paiement_fractionne_concurrent"]
        + alea.normal(0, 0.5, n)  # ce que les données ne diront jamais
    )
    df["signe"] = alea.random(n) < 1 / (1 + np.exp(-logit))
    # Données réelles = données incomplètes.
    df.loc[alea.random(n) < 0.12, "taux_abandon"] = np.nan
    return df
