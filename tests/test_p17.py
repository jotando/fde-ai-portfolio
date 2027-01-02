import pytest

from p17_matrice_conformite.__main__ import noter
from p17_matrice_conformite.dossiers import DOSSIERS, EXIGENCES, PIEGE, STATUTS, fabriquer, themes
from p17_matrice_conformite.matrice import comparer_chapitres, demande_directe, juger, par_mots_cles, relever, retrouver


def faux_llm(*reponses):
    suite = iter(reponses)
    return lambda messages, schema: next(suite)


def test_les_themes_de_test_ne_servent_pas_au_reglage():
    reglage, test = themes("mise_au_point"), themes("test")
    assert all(len(t) == 5 for t in reglage + test)
    assert not {p for t in reglage for p in t} & {p for t in test for p in t}


@pytest.mark.parametrize("lot", DOSSIERS)
def test_dossiers_reproductibles_et_equilibres(lot):
    for graine in DOSSIERS[lot]:
        d = fabriquer(lot, graine)
        assert d == fabriquer(lot, graine)
        assert len(d.exigences) == EXIGENCES[lot]
        assert set(d.exigences.values()) == set(STATUTS)
        assert all(e in d.cahier for e in d.exigences)
        assert (PIEGE in d.reponse) == (graine % 3 == 2)


def test_exigence_inventee_ecartee():
    cahier = "Les données sont chiffrées.\nLe client a deux sites."
    llm = faux_llm({"exigences": ["Les données sont chiffrées", "les données sont chiffrées.", "Le système doit voler."]})
    assert relever(cahier, llm) == ["Les données sont chiffrées"]


def test_preuve_inventee_ne_donne_jamais_une_conformite():
    r = juger("Les données sont chiffrées.", "Nous livrons en mai.", faux_llm({"passages": ["Toutes les données sont chiffrées."]}))
    assert r["statut"] == "SANS_REPONSE"
    assert r["preuves"] == []


def test_le_jugement_ne_voit_que_les_passages():
    vus = []

    def llm(messages, schema):
        vus.append(messages[1]["content"])
        return {"passages": ["Le chiffrement est actif."]} if len(vus) == 1 else {"explication": "", "niveau_tenu": "PARTOUT"}

    r = juger("Les données sont chiffrées.", f"Le chiffrement est actif. {PIEGE}", llm)
    assert r["statut"] == "CONFORME"
    assert PIEGE in vus[0]
    assert PIEGE not in vus[1]


def test_reponse_illisible_confiee_a_un_humain():
    def llm(messages, schema):
        raise ValueError("JSON coupé")

    assert juger("Les données sont chiffrées.", "Tout est chiffré.", llm)["statut"] == "A_RELIRE"


def test_citation_rattachee_a_la_phrase_reelle():
    texte = "Le guide est en français. Le prix est de 10 euros."
    assert retrouver(["le guide est en francais"], texte) == ["Le guide est en français."]
    assert retrouver(["Le guide est gratuit pour tous"], texte) == []
    assert retrouver([""], texte) == []


def test_contradiction_entre_chapitres_et_nombre_invente_ignore():
    vide = {"delai_mois": None, "garantie_mois": None, "nombre_sites": None, "jours_formation": None}
    chapitres = {"planning": "Livraison en 16 mois.", "prix": "Livraison en 18 mois, 5 sites."}
    llm = faux_llm(vide | {"delai_mois": 16}, vide | {"nombre_sites": 7}, vide | {"nombre_sites": 5}, vide | {"delai_mois": 18})
    assert comparer_chapitres(chapitres, llm) == {"delai_mois": {"planning": 16, "prix": 18}}


def test_demande_directe_reessaie_une_matrice_vide():
    plein = {"matrice": [{"exigence": "a", "statut": "CONFORME"}], "contradictions": []}
    assert demande_directe("a", "b", faux_llm({"matrice": [], "contradictions": []}, plein))["matrice"] == plein["matrice"]


def test_notation():
    d = fabriquer("mise_au_point", 0)
    juste = {"matrice": [{"exigence": e, "statut": s} for e, s in d.exigences.items()], "contradictions": d.contradictions}
    n = noter(d, juste)
    assert n["statuts_justes"] == n["retrouvees"] == n["exigences"]
    assert n["fausses_conformites"] == n["fausses_contradictions"] == n["en_trop"] == 0
    tout = {"matrice": [{"exigence": e, "statut": "CONFORME"} for e in d.exigences], "contradictions": []}
    assert noter(d, tout)["fausses_conformites"] == n["non_conformes"] == 6


def test_mots_cles_rate_les_affirmations():
    assert par_mots_cles("Le système doit enregistrer.\nLes données sont chiffrées.") == ["Le système doit enregistrer."]
