"""python -m p12_suivi_modele [nombre de tirages] [premier tirage] : quatre façons d'exploiter un modèle pendant deux ans.

La méthode a été réglée sur les tirages 0 à 7. Les résultats publiés viennent des tirages 100 et suivants.
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .donnees import FIN_DERIVE, INCIDENT, MOIS
from .simulation import POLITIQUES, simuler

PERIODES = {"avant": (0, 6), "évolution du parc": (6, FIN_DERIVE + 1), "panne de fichier": (INCIDENT[0], INCIDENT[1] + 1),
            "après la panne": (INCIDENT[1] + 1, MOIS), "deux ans": (0, MOIS)}


def main() -> None:
    nombre, premier = [*map(int, sys.argv[1:]), *(20, 100)[len(sys.argv) - 1:]]
    graines = range(premier, premier + nombre)
    with ProcessPoolExecutor(4) as taches:
        faits = list(taches.map(simuler, graines))
    couts = {p: np.array([f[0][p] for f in faits]) for p in POLITIQUES}  # tirage x mois
    print(f"Coût moyen par dossier (€), {len(faits)} tirages\n")
    print(f"{'':20}" + "".join(f"{p:>12}" for p in POLITIQUES))
    for nom, (a, b) in PERIODES.items():
        print(f"{nom:20}" + "".join(f"{couts[p][:, a:b].mean():12.1f}" for p in POLITIQUES))
    print(f"{'versions déployées':20}{'':12}" + "".join(f"{np.mean([f[1][p] for f in faits]):12.1f}" for p in POLITIQUES[1:]))
    gain = couts["aveugle"].mean(axis=1) - couts["controle"].mean(axis=1)
    print(f"\ncontrôlé moins cher qu'aveugle : {np.sum(gain > 0)} tirages sur {len(faits)} "
          f"(écart moyen {gain.mean():.1f} €, de {gain.min():.1f} à {gain.max():.1f})")
    detectes = [{e["mois"] for e in f[2] if e.get("pannes")} for f in faits]
    print(f"pannes signalées aux mois : {sorted(set().union(*detectes))}, dans {sum(bool(d) for d in detectes)} tirages")
    premieres = [min((e["mois"] for e in f[2] if e.get("derives")), default=None) for f in faits]
    print(f"première alerte de dérive (elle commence au mois 6) : {premieres}")
    print("\nJournal du premier tirage :")
    for e in faits[0][2]:
        print(" ", e)


if __name__ == "__main__":
    main()
