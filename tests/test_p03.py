import numpy as np

from p03_dl_trajectoires.donnees import CLASSES, PAS, generer, variables_expertes
from p03_dl_trajectoires.reseau import entrainer, probabilites


def test_donnees_reproductibles_et_completes():
    X, y = generer(200, graine=1)
    X2, _ = generer(200, graine=1)
    assert np.array_equal(X, X2)
    assert X.shape == (200, 2, PAS) and np.isfinite(X).all()
    assert set(y) == set(range(len(CLASSES)))
    assert np.isfinite(variables_expertes(X)).all()


def test_le_reseau_apprend():
    (X, y), (X_val, y_val), (X_test, y_test) = (generer(n, g) for n, g in [(500, 1), (150, 2), (300, 3)])
    p = probabilites(entrainer(X, y, X_val, y_val, epoques=8), X_test)
    assert np.allclose(p.sum(axis=1), 1, atol=1e-4)
    assert (p.argmax(1) == y_test).mean() > 0.8
