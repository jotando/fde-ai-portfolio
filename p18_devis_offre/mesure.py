"""Compare les méthodes sur des entreprises fictives : un passé pour apprendre, puis de nouvelles offres pour juger."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .devis import METHODES, OBJECTIF, apprendre, chiffrer
from .monde import cout_reel, realiser, tirer_offre
from .planning import annoncer, delai

PASSE, NEUVES, DELAIS = 40, 400, 60  # projets terminés, offres à chiffrer, offres dont on teste aussi le délai
REPETITIONS = 20


def historique(hasard: np.random.Generator, n: int = PASSE) -> list:
    return [(o, *realiser(o, hasard)) for o in (tirer_offre(hasard) for _ in range(n))]


def essayer(graine: int, passe: int = PASSE) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Une entreprise fictive : son passé, puis de nouvelles offres. Rapport annoncé / réel par méthode, et délais tenus."""
    hasard = np.random.default_rng(graine)
    e = apprendre(historique(hasard, passe))
    rapports, risquee, tenus, annonces = [], [], [], []
    for i in range(NEUVES):
        o = tirer_offre(hasard)
        charge, survenus = realiser(o, hasard)
        reel = cout_reel(o, charge, survenus)
        rapports.append([chiffrer(m, o, e, hasard) / reel for m in METHODES])
        risquee.append(o.probable[o.categorie == 2].sum() / o.probable.sum())
        if i < DELAIS:
            a, vrai = list(annoncer(o, e, hasard).values()), delai(o, charge)
            tenus.append([x >= vrai for x in a])
            annonces.append([x / vrai for x in a])
    return np.array(rapports), np.array(risquee), np.array(tenus), np.array(annonces)


def mesurer(premier: int = 100, passe: int = PASSE) -> None:
    with ProcessPoolExecutor(8) as bassin:
        r = list(bassin.map(essayer, range(premier, premier + REPETITIONS), [passe] * REPETITIONS))
    rapports, risquee = np.concatenate([x[0] for x in r]), np.concatenate([x[1] for x in r])
    sages, folles = risquee == 0, risquee > 0.3
    print(f"{len(rapports)} offres, {REPETITIONS} entreprises de {passe} projets passés. Objectif : tenir {OBJECTIF:.0%} des devis.\n")
    print(f"{'':20}{'tenus':>8}{'sans recherche':>16}{'recherche > 30 %':>18}{'annoncé / réel':>16}{'perte moyenne':>15}{'min-max tenus':>16}")
    for k, m in enumerate(METHODES):
        q = rapports[:, k]
        par = [np.mean(x[0][:, k] >= 1) for x in r]
        perte = np.mean(np.maximum(1 - q, 0))
        print(f"{m:20}{np.mean(q >= 1):>8.0%}{np.mean(q[sages] >= 1):>16.0%}{np.mean(q[folles] >= 1):>18.0%}"
              f"{q.mean():>16.2f}{perte:>15.1%}{min(par):>9.0%}-{max(par):.0%}")
    print(f"({sages.sum()} offres sans recherche, {folles.sum()} avec plus de 30 % de recherche)")
    tenus, annonces = np.concatenate([x[2] for x in r]), np.concatenate([x[3] for x in r])
    print(f"\nDélais, sur {len(tenus)} offres :")
    for k, nom in enumerate(["sans_charge", "avec_charge", "avec_charge_et_risque"]):
        print(f"{nom:24}tenus {tenus[:, k].mean():>5.0%}   annoncé / réel {annonces[:, k].mean():.2f}")
