"""Trajectoires de navires simulées : 128 relevés de vitesse et de changement de cap."""

import numpy as np

CLASSES = ["transit", "peche", "derive", "attente"]
PAS = 128


def _transit(a: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    vitesse = np.full(PAS, a.uniform(5, 15))
    if a.random() < 0.5:  # ralentissement ponctuel : trafic, météo, approche
        debut, duree = a.integers(0, PAS - 40), a.integers(15, 40)
        vitesse[debut:debut + duree] *= a.uniform(0.3, 0.7)
    cap = np.zeros(PAS)
    cap[a.integers(0, PAS, a.integers(1, 7))] = a.uniform(-60, 60)  # points de route
    return vitesse, cap


def _peche(a: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Alterne traits de chalut lents et repositionnements rapides, avec demi-tour entre les deux."""
    vitesse, cap = np.zeros(PAS), np.zeros(PAS)
    lente, rapide = a.uniform(2.5, 5), a.uniform(6, 11)
    i, en_peche = 0, a.random() < 0.5
    while i < PAS:
        duree = a.integers(12, 30) if en_peche else a.integers(5, 15)
        vitesse[i:i + duree] = lente if en_peche else rapide
        cap[i] = a.choice([-1, 1]) * a.uniform(30, 160)
        i, en_peche = i + duree, not en_peche
    return vitesse, cap


def _derive(a: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Machine arrêtée : vitesse faible et cap qui tourne lentement avec la marée."""
    phase = np.linspace(0, a.uniform(1, 4) * np.pi, PAS) + a.uniform(0, 2 * np.pi)
    return a.uniform(1, 4) * (1 + 0.4 * np.sin(phase)), a.uniform(2, 9) * np.cos(phase)


def _attente(a: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Allers-retours réguliers à vitesse presque constante."""
    cap, periode = np.zeros(PAS), a.integers(10, 26)
    cap[a.integers(0, periode)::periode] = a.choice([-1, 1]) * a.uniform(60, 170)
    return np.full(PAS, a.uniform(3, 9)), cap


GENERATEURS = [_transit, _peche, _derive, _attente]


def generer(n: int, graine: int, bruit: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Retourne X (n, 2, 128) et y (n,). `bruit` multiplie le bruit de mesure."""
    a = np.random.default_rng(graine)
    y = a.integers(0, len(CLASSES), n)
    X = np.empty((n, 2, PAS), dtype=np.float32)
    for k, classe in enumerate(y):
        vitesse, cap = GENERATEURS[classe](a)
        vitesse = np.clip(vitesse + a.normal(0, 0.8 * bruit, PAS), 0, None)
        cap = cap + a.normal(0, 8 * bruit, PAS)
        # Positions manquantes : on répète la dernière valeur connue.
        manquant = a.random(PAS) < 0.10 * bruit
        manquant[0] = False
        dernier = np.maximum.accumulate(np.where(manquant, 0, np.arange(PAS)))
        X[k] = vitesse[dernier] / 10, cap[dernier] / 60
    return X, y


def resumes_simples(X: np.ndarray) -> np.ndarray:
    """Ce qu'on calcule en premier : moyenne et écart type de chaque signal."""
    return np.concatenate([X.mean(axis=2), X.std(axis=2)], axis=1)


def variables_expertes(X: np.ndarray) -> np.ndarray:
    """Ce qu'un expert métier ajouterait après analyse : quantiles, lissage, rythme."""
    lisse = np.apply_along_axis(lambda s: np.convolve(s, np.ones(7) / 7, "valid"), 2, X)
    centre = X - X.mean(axis=2, keepdims=True)
    energie = (centre**2).sum(axis=2) + 1e-9
    rythme = [(centre[:, :, d:] * centre[:, :, :-d]).sum(axis=2) / energie for d in (1, 5, 10, 15, 20, 25)]
    grands_virages = (np.abs(X[:, 1]) > 0.5).mean(axis=1, keepdims=True)
    quantiles = np.quantile(X, [0.1, 0.5, 0.9], axis=2).transpose(1, 0, 2).reshape(len(X), -1)
    return np.concatenate([resumes_simples(X), lisse.std(axis=2), quantiles, grands_virages, *rythme], axis=1)
