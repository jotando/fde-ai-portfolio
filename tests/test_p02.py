import pandas as pd
from sklearn.metrics import roc_auc_score

from p02_ml_prospects.__main__ import modeles, separer, signatures_parmi_les_appels
from p02_ml_prospects.donnees import VARIABLES, generer


def test_pas_de_fuite_du_futur():
    passe, suite = separer(generer(1000))
    assert passe["date_contact"].max() < suite["date_contact"].min()
    assert "signe" not in VARIABLES


def test_signatures_a_capacite_fixe():
    signe = pd.Series([True] * 10 + [False] * 90)
    assert signatures_parmi_les_appels(range(100, 0, -1), signe) == 10
    assert signatures_parmi_les_appels(range(100), signe) == 0


def test_les_modeles_battent_nettement_le_hasard():
    passe, suite = separer(generer(3000))
    for modele in modeles().values():
        proba = modele.fit(passe[VARIABLES], passe["signe"]).predict_proba(suite[VARIABLES])[:, 1]
        assert roc_auc_score(suite["signe"], proba) > 0.7
