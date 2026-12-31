import numpy as np

from p12_suivi_modele.donnees import INCIDENT, KM, generer
from p12_suivi_modele.simulation import simuler
from p12_suivi_modele.suivi import Suivi, cout, entrainer, invraisemblables, psi


def mois(m, graine=0):
    return generer(m, np.random.default_rng(graine))


def test_cout():
    assert cout(np.array([True, False, True, False]), np.array([1, 1, 0, 0])) == (900 + 150) / 4


def test_psi_nul_sans_changement_et_eleve_apres_derive():
    a, b, c = mois(0)[0], mois(1, 1)[0], mois(15)[0]
    assert psi(a[:, 0], b[:, 0]) < 0.05
    assert psi(a[:, 3], c[:, 3]) > 0.2


def test_une_panne_de_fichier_n_est_pas_une_derive():
    reference = mois(0)[0]
    assert invraisemblables(reference, mois(INCIDENT[0])[0]) == [KM]
    assert invraisemblables(reference, mois(15)[0]) == []


def suivi(politique):
    passe = [mois(-m, m) for m in range(7, 0, -1)]
    x, y = map(np.concatenate, zip(*passe[:5], strict=True))
    return Suivi(politique, entrainer(x, y), x, passe)


def test_colonne_en_panne_neutralisee_sans_toucher_au_fichier_recu():
    s, x = suivi("controle"), mois(INCIDENT[0])[0]
    copie = x.copy()
    s.recevoir(17, x)
    assert np.all(s.recu[:, KM] == np.median(s.reference[:, KM]))
    assert np.array_equal(x, copie)
    assert s.journal[0]["pannes"] == ["kilometrage"]


def test_pas_de_remplacement_sans_gain():
    s = suivi("controle")
    x, y = mois(0)
    s.recevoir(0, x)
    s.apprendre(0, y)
    a = suivi("aveugle")
    a.recevoir(0, x)
    a.apprendre(0, y)
    assert s.versions <= a.versions == 2


def test_les_reponses_recentes_ne_sont_pas_utilisees(monkeypatch):
    appris = []
    monkeypatch.setattr("p12_suivi_modele.suivi.entrainer", lambda x, y: appris.append(len(x)) or modele)
    s = suivi("aveugle")
    modele = s.modele
    x, y = mois(0)
    s.recevoir(0, x)
    s.apprendre(0, y)
    assert appris == [5 * 2000]
    assert len(s.historique) == 8


def test_simulation_reproductible():
    a, b = simuler(3), simuler(3)
    assert a[0] == b[0]
    assert np.mean(a[0]["controle"]) < np.mean(a[0]["fige"])
