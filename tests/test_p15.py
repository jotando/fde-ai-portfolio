import json
from dataclasses import replace

import pytest

from p15_avis_marques.arbitrage import derniere, etoiles, mesurer_brut, mesurer_corrige, par_lecture
from p15_avis_marques.lecture import DONNEES, charger, par_modele, par_mots_cles
from p15_avis_marques.marche import MARQUES, Avis, Marche, tirer

LECTURES = {"bon": {"theme": "gout", "satisfait": True}, "mauvais": {"theme": "gout", "satisfait": False},
            "colis": {"theme": "livraison", "satisfait": False}}


def avis(marque, canal, phrase, debut, nombre):
    return [Avis(marque, canal, debut + i, 5 if phrase == "bon" else 1, phrase, phrase != "colis") for i in range(nombre)]


def marche(liste, en_ligne=0.5):
    return Marche(liste, {m: {"en ligne": en_ligne, "magasin": 1 - en_ligne} for m in MARQUES}, {})


def test_une_plainte_de_livraison_ne_compte_pas_contre_le_produit():
    m = marche(avis("Alba", "en ligne", "bon", 0, 50) + avis("Alba", "en ligne", "colis", 100, 50))
    assert mesurer_brut(m, "Alba", etoiles).satisfaction == 0.5
    assert mesurer_brut(m, "Alba", par_lecture(LECTURES)).satisfaction == 1


def test_un_compte_qui_se_repete_ne_compte_qu_une_fois():
    honnetes = avis("Alba", "en ligne", "mauvais", 0, 50) + avis("Alba", "magasin", "mauvais", 100, 50)
    campagne = [replace(a, auteur=-1) for a in avis("Alba", "en ligne", "bon", 200, 100)]
    assert mesurer_brut(marche(honnetes + campagne), "Alba", etoiles).satisfaction == 0.5
    assert mesurer_corrige(marche(honnetes + campagne), "Alba", etoiles).satisfaction < 0.05


def test_chaque_canal_pese_selon_ses_ventes():
    m = marche(avis("Alba", "en ligne", "mauvais", 0, 900) + avis("Alba", "magasin", "bon", 1000, 100), en_ligne=0.2)
    assert mesurer_corrige(m, "Alba", etoiles).satisfaction == pytest.approx(0.8, abs=0.02)


def test_prudence_attend_quand_l_ecart_est_faible():
    def un(marque, i, bons):
        return [a for c, j in (("en ligne", i), ("magasin", i + 500)) for a in (
            avis(marque, c, "bon", j, bons) + avis(marque, c, "mauvais", j + 100, 100 - bons))]
    proches = marche([a for i, m in enumerate(MARQUES) for a in un(m, i * 1000, 70 + i)])
    nets = marche([a for i, m in enumerate(MARQUES) for a in un(m, i * 1000, 30 + 20 * i)])
    assert derniere(proches, etoiles, prudence=1.64) is None and derniere(proches, etoiles) == "Alba"
    assert derniere(nets, etoiles, prudence=1.64) == "Alba"


def test_tirage_reproductible_et_defauts_presents():
    textes = charger("test")
    a = tirer(3, textes)
    assert a.avis == tirer(3, textes).avis
    assert any(x.auteur < 0 for x in a.avis) and any(not x.produit for x in a.avis)


def test_lots_separes_et_lectures_completes():
    dev, test = charger("mise_au_point"), charger("test")
    assert not {a["texte"] for a in dev} & {a["texte"] for a in test}
    for lectures in json.loads((DONNEES / "lectures.json").read_text(encoding="utf-8")).values():
        assert set(lectures) == {a["id"] for a in test}


def test_lecture():
    assert par_modele("…", lambda m, s: {"analyse": "", "opinion": "positive", "theme": "prix"}) == {
        "theme": "prix", "satisfait": True}
    assert par_mots_cles("Colis arrivé avec du retard") == {"theme": "livraison", "satisfait": False}
