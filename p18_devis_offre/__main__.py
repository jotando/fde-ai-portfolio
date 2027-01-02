"""python -m p18_devis_offre [mesurer [premier tirage] [projets passés]] : chiffre l'offre d'exemple, ou compare les méthodes.

Les essais ont utilisé les tirages 0 à 19. Les résultats publiés viennent des tirages 100 à 119.
"""

import sys

import numpy as np

from .devis import METHODES, apprendre, chiffrer, simuler_couts
from .mesure import historique, mesurer
from .monde import lire_offre
from .planning import annoncer, durees, planifier, renforts


def exemple() -> None:
    offre, lots, equipes = lire_offre()
    hasard = np.random.default_rng(1)
    e = apprendre(historique(hasard))
    print("Coût à annoncer, en milliers d'euros")
    for m in METHODES:
        print(f"  {m:20}{chiffrer(m, offre, e, hasard) / 1000:>8.0f}")
    couts = simuler_couts(offre, e, hasard, 20_000)
    print("\nSelon le risque accepté (simulation calée)")
    for q in (0.5, 0.7, 0.8, 0.9):
        print(f"  tenir {q:.0%} du temps {np.quantile(couts, q) / 1000:>8.0f}")
    print("\nDélai à annoncer, en semaines")
    for nom, d in annoncer(offre, e, hasard).items():
        print(f"  {nom:24}{d:>4}")
    d = durees(offre, offre.charge[:, 1])
    debut = planifier(offre, d)
    print("\nPlanning avec les charges probables (un dièse = deux semaines)")
    for i in np.argsort(debut, kind="stable"):
        print(f"  {lots[i]:28}{equipes[offre.equipe[i]]:10}{' ' * (debut[i] // 2)}{'#' * max(1, d[i] // 2)}")
    print("\nUne personne de plus, délai gagné (semaines)")
    for nom, gain in zip(equipes, renforts(offre, e, 2), strict=True):
        print(f"  {nom:10}{gain:>4}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["mesurer"]:
        mesurer(*map(int, sys.argv[2:4]))
    else:
        exemple()
