from dataclasses import replace

import numpy as np
import pytest

from p18_devis_offre.devis import apprendre, chiffrer, simuler_couts
from p18_devis_offre.mesure import historique
from p18_devis_offre.monde import VRAI_COMMUN, VRAI_MEDIAN, VRAI_OUBLI, cout_reel, lire_offre, tirer_offre
from p18_devis_offre.planning import chemin_critique, delai, durees, planifier, renforts


@pytest.fixture(scope="module")
def experience():
    return apprendre(historique(np.random.default_rng(3), 300))


def test_cout_reel_compte_charges_et_risques_survenus():
    o = lire_offre()[0]
    attendu = o.probable.sum() + o.impact[1]
    assert cout_reel(o, o.charge[:, 1], np.array([False, True, False])) == pytest.approx(attendu)


def test_apprend_les_depassements_du_passe(experience):
    assert np.allclose(np.exp(experience.mediane), VRAI_MEDIAN, rtol=0.06)
    assert experience.commun == pytest.approx(VRAI_COMMUN, abs=0.03)
    assert experience.oubli == pytest.approx(VRAI_OUBLI, abs=0.12)


def test_une_offre_plus_incertaine_coute_plus_cher_a_engager(experience):
    o = lire_offre()[0]
    sage, folle = (replace(o, categorie=np.full(len(o.categorie), c)) for c in (0, 2))
    for methode in ("bareme", "simulation_calee"):
        a, b = (chiffrer(methode, x, experience, np.random.default_rng(0)) for x in (sage, folle))
        assert a < b
    assert chiffrer("forfait", sage, experience, None) == chiffrer("forfait", folle, experience, None)


def test_le_devis_cale_couvre_huit_tirages_sur_dix(experience):
    o = lire_offre()[0]
    prix = chiffrer("simulation_calee", o, experience, np.random.default_rng(0))
    assert np.mean(simuler_couts(o, experience, np.random.default_rng(1), 20_000) <= prix) == pytest.approx(0.8, abs=0.03)


def test_planning_respecte_dependances_et_equipes():
    for graine in range(40):
        hasard = np.random.default_rng(graine)
        o = tirer_offre(hasard)
        d = durees(o, o.charge[:, 1])
        debut = planifier(o, d)
        for i, avant in enumerate(o.apres):
            assert all(debut[p] + d[p] <= debut[i] for p in avant)
        for semaine in range(int((debut + d).max())):
            actifs = (debut <= semaine) & (semaine < debut + d)
            charge = np.bincount(o.equipe[actifs], o.personnes[actifs], minlength=len(o.disponibles))
            assert np.all(charge <= o.disponibles)
        assert (debut + d).max() >= chemin_critique(o, d)


def test_sans_limite_d_equipe_on_retrouve_le_chemin_critique():
    o = lire_offre()[0]
    assert delai(o, o.charge[:, 1], np.full(4, 99)) == chemin_critique(o, durees(o, o.charge[:, 1]))


def test_le_renfort_utile_est_dans_l_equipe_surchargee(experience):
    o, _, equipes = lire_offre()
    gains = dict(zip(equipes, renforts(o, experience, 0, 80), strict=True))
    assert gains["logiciel"] == max(gains.values()) > 0


def test_offre_mal_ecrite_refusee(tmp_path):
    from p18_devis_offre import monde
    texte = (monde.Path(monde.__file__).parent / "offre.toml").read_text(encoding="utf-8")
    f = tmp_path / "offre.toml"
    for avant, apres in (("[110, 120, 145]", "[130, 120, 145]"), ("personnes = 3\ncategorie", "personnes = 9\ncategorie"),
                         ('apres = ["Architecture"]', 'apres = ["Lot inconnu"]')):
        f.write_text(texte.replace(avant, apres, 1), encoding="utf-8")
        with pytest.raises(ValueError):
            lire_offre(f)
