import json
from datetime import date

import pytest

from p14_conseiller_boutique.__main__ import corrige, juger
from p14_conseiller_boutique.boutique import DONNEES, PRODUITS, Criteres, chercher, compromis, disponibilites
from p14_conseiller_boutique.conseillers import agent, comprendre, comprendre_puis_chercher, par_mots_cles

VIDE = {"budget_max": None, "categorie": None, "couleurs": [], "couleurs_souhaitees": [], "date_limite": None,
        "exclues": [], "matieres": [], "taille": None, "ville": None}


def suite(*reponses):
    """Un faux modèle qui rend ces réponses dans l'ordre et garde les messages reçus."""
    file, recus = list(reponses), []

    def llm(messages, schema):
        recus.append(messages[-1]["content"])
        return file.pop(0)
    llm.recus = recus
    return llm


@pytest.mark.parametrize("ville, attendu", [("Lyon", date(2026, 3, 10)), ("Nice", date(2026, 3, 12)), ("Milan", date(2026, 3, 16))])
def test_delai_de_retrait(ville, attendu):
    assert disponibilites("S04", ville)[0] == (attendu, "Lyon")


def test_la_taille_compte_dans_le_stock():
    assert disponibilites("C01", "Lyon", "90")[0][0] == date(2026, 3, 10)
    assert disponibilites("C01", "Lyon", "85")[0][0] == date(2026, 3, 12)
    assert disponibilites("C01", "Lyon", "100") == []


def test_toutes_les_exigences_sont_respectees():
    c = Criteres(categorie="sac", couleurs=["noir"], exclues=["toile"], budget_max=2500, ville="Paris", date_limite="2026-03-11")
    assert chercher(c) == ["S01"]


def test_compromis_leve_une_seule_exigence():
    c = Criteres(categorie="foulard", couleurs=["rouge"], matieres=["soie"], ville="Lyon", date_limite="2026-03-13")
    assert chercher(c) == []
    propositions = compromis(c)
    assert propositions["date_limite"] == ["F02"] and propositions["couleurs"] == ["F01"]
    assert "ville" not in propositions


def test_la_fiche_est_transmise_d_un_message_a_l_autre():
    llm = suite({**VIDE, "categorie": "sac", "ville": "Paris"}, {**VIDE, "categorie": "sac", "ville": "Paris", "taille": 42})
    assert comprendre(["un sac à Paris", "en 42"], llm) == Criteres(categorie="sac", ville="Paris", taille="42")
    assert "'ville': 'Paris'" in llm.recus[1]


def test_un_souhait_n_est_pas_une_exigence():
    llm = suite({**VIDE, "categorie": "sac", "couleurs_souhaitees": ["rouge"], "budget_max": 1500, "ville": "Nice",
                 "date_limite": "2026-03-11"})
    assert comprendre_puis_chercher(["…"], llm) == "S03"


def test_l_agent_lit_puis_conclut():
    llm = suite({"action": "chercher", "categorie": "ceinture"}, {"action": "retrait", "ref": "C01", "ville": "Lyon"},
                {"action": "conclure", "analyse": "", "ref": "C01"})
    assert agent(["une ceinture"], llm) == "C01"
    assert "C03" in llm.recus[1] and "taille 90 : à partir du 2026-03-10" in llm.recus[2]


def test_l_agent_s_arrete():
    assert agent(["…"], lambda m, s: {"action": "chercher", "categorie": "sac"}) is None


def test_mots_cles_et_jugement():
    assert par_mots_cles(["Un sac noir en cuir à Lyon aujourd'hui"]) == "S01"
    assert [juger(["S01"], "S01"), juger(["S01"], None), juger([], None), juger([], "S01")] == [
        "juste", "manqué", "juste", "promesse fausse"]


def test_catalogue_coherent():
    assert all(p["prix"] > 0 and p["stock"] for p in PRODUITS.values())


def test_corrige_fixe_a_la_main():
    cas = {c["id"]: c for c in json.loads((DONNEES / "test.json").read_text(encoding="utf-8"))}
    assert corrige(cas["t03"]) == [] and corrige(cas["t04"]) == ["H04", "H05"] and corrige(cas["t01"]) == ["S02"]
    assert sum(not corrige(c) for c in cas.values()) == 6
