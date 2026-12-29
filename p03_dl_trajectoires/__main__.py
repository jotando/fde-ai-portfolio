"""Compare variables calculées à la main et réseau : uv run python -m p03_dl_trajectoires"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix

from .donnees import CLASSES, generer, resumes_simples, variables_expertes
from .reseau import entrainer, probabilites

SEUIL = 0.90  # en dessous, la trajectoire part chez un opérateur


def melanger(n: int, graine_normale: int, graine_bruitee: int) -> tuple[np.ndarray, np.ndarray]:
    """Moitié mer normale, moitié signal dégradé."""
    lots = [generer(n, graine_normale), generer(n, graine_bruitee, bruit=1.5)]
    return np.concatenate([X for X, _ in lots]), np.concatenate([y for _, y in lots])


def main() -> None:
    tests = {"Mer normale": generer(2000, graine=3), "Bruit x 1,5": generer(2000, graine=4, bruit=1.5)}
    # Même volume dans les deux cas : seule la variété des données change.
    entrainements = {
        "Appris sur mer normale": (generer(2000, graine=1), generer(500, graine=2)),
        "Appris sur bruit varié": (melanger(1000, 1, 5), melanger(250, 2, 6)),
    }
    print(f"{'Exactitude sur 2 000 trajectoires':<36}" + "".join(f"{t:>14}" for t in tests))
    for contexte, ((X, y), (X_val, y_val)) in entrainements.items():
        print(contexte)
        predicteurs = {}
        for nom, calcul in [("Forêt + résumés simples", resumes_simples),
                            ("Forêt + variables expertes", variables_expertes)]:
            foret = RandomForestClassifier(200, random_state=0, n_jobs=4).fit(calcul(X), y)
            predicteurs[nom] = lambda Z, foret=foret, calcul=calcul: foret.predict(calcul(Z))
        reseau = entrainer(X, y, X_val, y_val, epoques=20)
        predicteurs["Réseau convolutif, signal brut"] = lambda Z, r=reseau: probabilites(r, Z).argmax(1)
        for nom, predire in predicteurs.items():
            scores = [(predire(Z) == cible).mean() for Z, cible in tests.values()]
            print(f"  {nom:<34}" + "".join(f"{s:>14.1%}" for s in scores))

    # La suite porte sur le dernier réseau, appris sur bruit varié.
    print(f"\nTri automatique au-dessus de {SEUIL:.0%} de confiance :")
    for nom, (Z, cible) in tests.items():
        p = probabilites(reseau, Z)
        sur = p.max(1) >= SEUIL
        juste = (p.argmax(1) == cible)[sur].mean()
        print(f"  {nom:<12} {sur.mean():.1%} traitées seules, dont {juste:.1%} justes")

    Z, cible = tests["Mer normale"]
    print("\nConfusions du réseau en mer normale (lignes = réalité) :")
    print(" " * 10 + "".join(f"{c:>10}" for c in CLASSES))
    for nom, ligne in zip(CLASSES, confusion_matrix(cible, probabilites(reseau, Z).argmax(1))):
        print(f"{nom:<10}" + "".join(f"{v:>10}" for v in ligne))


if __name__ == "__main__":
    main()
