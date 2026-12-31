import json
from datetime import date

import pytest

from p10_cartographie_si.carte import DONNEES, charger, ecarts, impact, indicateurs, mermaid
from p10_cartographie_si.lecture import Proposition, appliquer, controler, lire

AUJOURDHUI = date(2026, 12, 31)
TEXTE = "La plateforme capteurs passe désormais par événement pour prévenir la maintenance. Rien d'autre ne change."
CITATION = "La plateforme capteurs passe désormais par événement pour prévenir la maintenance."


@pytest.fixture
def carte():
    return charger()


def test_indicateurs(carte):
    i = indicateurs(carte, AUJOURDHUI)
    assert i["applications"] == 16
    assert i["complétude"] == 15 / 16
    assert i["fraîcheur"] == 13 / 16


def test_ecarts_les_acces_directs_d_abord(carte):
    trouves = ecarts(carte, AUJOURDHUI)
    assert trouves[0][0] == "Accès direct à une base"
    assert ("Sans responsable", "CAPTEUR") in {e[:2] for e in trouves}
    assert ("Deux maîtres pour une donnée", "abonnements") in {e[:2] for e in trouves}


def test_impact_indirect_avec_son_chemin(carte):
    touches = impact(carte, "PLANIF")
    assert touches["COMPTA"] == ["PLANIF", "ROULEM", "PAIE", "COMPTA"]
    assert "BILLET" not in touches
    assert impact(carte, "COMPTA") == {}


def test_impact_supporte_une_boucle(carte):
    boucle = appliquer(carte, [Proposition("ajout", "COMPTA", "PLANIF", "api", "")])
    assert "PLANIF" not in impact(boucle, "PLANIF")


@pytest.mark.parametrize(("p", "motif"), [
    (Proposition("changement_mode", "CAPTEUR", "GMAO", "evenement", CITATION), ""),
    (Proposition("changement_mode", "CAPTEUR", "GMAO", "evenement", "Phrase inventée de toutes pièces."), "citation introuvable"),
    (Proposition("changement_mode", "CAPTEUR", "GMAO", "base", CITATION), "aucun changement de technique"),
    (Proposition("suppression", "GMAO", "CAPTEUR", "inconnu", CITATION), "flux absent de la carte"),
    (Proposition("ajout", "CAPTEUR", "GMAO", "base", CITATION), "flux déjà dans la carte"),
    (Proposition("ajout", "CAPTEUR", "HORS_CARTE", "api", CITATION), "application absente de la carte"),
])
def test_controle_des_propositions(carte, p, motif):
    assert controler(p, TEXTE, carte) == motif


def test_lecture_et_mise_a_jour(carte):
    def llm(messages, schema):
        c = {"action": "changement_mode", "source": "CAPTEUR", "destination": "GMAO", "mode": "evenement", "citation": CITATION}
        return {"changements": [c, c, {**c, "citation": "Une phrase absente du document."}]}
    gardees, rejetees = lire(TEXTE, carte, llm)
    assert len(gardees) == 1
    assert len(rejetees) == 1
    nouvelle = appliquer(carte, gardees)
    assert len(nouvelle.flux) == len(carte.flux)
    assert len(ecarts(nouvelle, AUJOURDHUI)) == len(ecarts(carte, AUJOURDHUI)) - 1


def test_attendus_coherents_avec_la_carte(carte):
    for lot in ("mise_au_point", "test"):
        for cas in json.loads((DONNEES / f"{lot}.json").read_text(encoding="utf-8")):
            for a in cas["attendu"]:
                p = Proposition(a["action"], a["de"], a["vers"], a["mode"], cas["texte"][:40])
                assert controler(p, cas["texte"], carte) == ""


def test_vue(carte):
    assert mermaid(carte).count("subgraph") == 8
