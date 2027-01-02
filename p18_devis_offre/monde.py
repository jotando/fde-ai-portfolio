"""Le monde fictif : des offres, et ce qu'elles ont vraiment coûté. Les méthodes de devis ne voient que les estimations et les projets passés."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CATEGORIES = ["connu", "nouveau", "recherche"]
# Hypothèses du monde : dépassement médian et dispersion par catégorie. Aucune méthode n'y a accès.
VRAI_MEDIAN = np.array([1.0, 1.15, 1.35])
VRAI_ECART = np.array([0.08, 0.20, 0.40])
VRAI_COMMUN = 0.10  # un projet mal parti dérive sur tous ses lots à la fois
VRAI_OUBLI = 1.3  # les équipes sous-estiment la probabilité des risques


@dataclass(frozen=True)
class Offre:
    categorie: np.ndarray  # indice dans CATEGORIES, un par lot
    charge: np.ndarray  # (lots, 3) : basse, probable, haute, en jours-personne
    cout_jour: np.ndarray
    probabilite: np.ndarray
    impact: np.ndarray  # euros
    equipe: np.ndarray
    personnes: np.ndarray
    apres: tuple[tuple[int, ...], ...]
    disponibles: np.ndarray  # personnes par équipe

    @property
    def probable(self) -> np.ndarray:
        """Coût probable de chaque lot, en euros."""
        return self.charge[:, 1] * self.cout_jour


def tirer_offre(hasard: np.random.Generator) -> Offre:
    n = int(hasard.integers(8, 15))
    parts = hasard.dirichlet([1.6, 1.0, 0.6])  # certaines offres sont sages, d'autres très risquées
    categorie = hasard.choice(3, n, p=parts)
    probable = hasard.lognormal(4.7, 0.5, n)
    bas = np.array([0.92, 0.87, 0.82])[categorie] * hasard.uniform(0.95, 1.03, n)
    haut = np.array([1.2, 1.5, 2.0])[categorie] * hasard.uniform(0.92, 1.1, n)
    cout_jour = hasard.uniform(550, 750, n)
    risques = int(hasard.integers(2, 6))
    apres = tuple(tuple(sorted(hasard.choice(i, min(i, int(hasard.integers(1, 3))), replace=False).tolist())) if i else ()
                  for i in range(n))
    disponibles = hasard.integers(3, 6, 3)
    equipe = hasard.integers(0, 3, n)
    return Offre(categorie, np.column_stack([bas * probable, probable, haut * probable]), cout_jour,
                 hasard.uniform(0.1, 0.45, risques), hasard.uniform(0.02, 0.1, risques) * (probable * cout_jour).sum(),
                 equipe, np.minimum(hasard.integers(2, 5, n), disponibles[equipe]), apres, disponibles)


def realiser(offre: Offre, hasard: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """(charge réelle de chaque lot, risques survenus)"""
    c = offre.categorie
    commun = hasard.normal(0, VRAI_COMMUN)
    ratio = VRAI_MEDIAN[c] * np.exp(commun + hasard.normal(0, VRAI_ECART[c]))
    return offre.charge[:, 1] * ratio, hasard.random(len(offre.probabilite)) < np.minimum(offre.probabilite * VRAI_OUBLI, 1)


def cout_reel(offre: Offre, charge: np.ndarray, survenus: np.ndarray) -> float:
    return float(charge @ offre.cout_jour + survenus @ offre.impact)


def lire_offre(fichier: Path = Path(__file__).parent / "offre.toml") -> tuple[Offre, list[str], list[str]]:
    """Lit une offre écrite à la main. Retourne aussi les noms des lots et des équipes."""
    d = tomllib.loads(fichier.read_text(encoding="utf-8"))
    lots, risques, equipes = d["lots"], d["risques"], list(d["equipes"])
    noms = [lot["nom"] for lot in lots]
    for i, lot in enumerate(lots):
        bas, probable, haut = lot["charge"]
        if not 0 < bas <= probable <= haut:
            raise ValueError(f"{lot['nom']} : il faut basse <= probable <= haute")
        if lot["personnes"] > d["equipes"][lot["equipe"]]["personnes"]:
            raise ValueError(f"{lot['nom']} : demande plus de personnes que l'équipe {lot['equipe']} n'en a")
        if any(p not in noms[:i] for p in lot["apres"]):
            raise ValueError(f"{lot['nom']} : un lot doit venir après ceux dont il dépend")
    return Offre(
        np.array([CATEGORIES.index(lot["categorie"]) for lot in lots]), np.array([lot["charge"] for lot in lots], float),
        np.array([d["equipes"][lot["equipe"]]["cout_jour"] for lot in lots], float),
        np.array([r["probabilite"] for r in risques]), np.array([r["impact"] for r in risques], float),
        np.array([equipes.index(lot["equipe"]) for lot in lots]), np.array([lot["personnes"] for lot in lots]),
        tuple(tuple(noms.index(p) for p in lot["apres"]) for lot in lots),
        np.array([d["equipes"][e]["personnes"] for e in equipes])), noms, equipes
