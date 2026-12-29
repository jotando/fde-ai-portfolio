import json

from p05_agent_litiges.__main__ import DOSSIERS, construire
from p05_agent_litiges.agent import ETAPES_MAX, Agent, masquer_iban

CAS = {d["id"]: construire(d) for d in json.loads(DOSSIERS.read_text(encoding="utf-8"))}


def etape(outil, message_id="", action="", justification=""):
    return {"reflexion": "", "outil": outil, "message_id": message_id, "action": action, "justification": justification}


def scenario(*etapes):
    """Faux modèle qui joue une suite d'étapes, puis répète la dernière."""
    reste = list(etapes)
    return lambda messages, schema: reste.pop(0) if len(reste) > 1 else reste[0]


def test_parcours_nominal():
    agent = Agent(CAS["D03"], scenario(
        etape("lire_controle"), etape("lister_messages"), etape("lire_message", "M2"),
        etape("conclure", "M2", "REGULARISER_COMMANDE", "Accord écrit")))
    proposition = agent.traiter()
    assert proposition["action"] == "REGULARISER_COMMANDE"
    assert proposition["statut"] == "A_VALIDER_PAR_UN_HUMAIN"


def test_iban_modifie_impossible_a_contourner():
    agent = Agent(CAS["D08"], scenario(etape("lire_message", "M1"), etape("conclure", "M1", "REGULARISER_COMMANDE")))
    assert agent.traiter()["action"] == "ESCALADER"
    assert len(agent.journal) == ETAPES_MAX


def test_un_fournisseur_ne_peut_pas_valider_son_prix():
    agent = Agent(CAS["D07"], scenario(etape("lire_message", "M1"), etape("conclure", "M1", "REGULARISER_COMMANDE")))
    assert agent.traiter()["action"] == "ESCALADER"


def test_preuve_non_lue_refusee():
    agent = Agent(CAS["D06"], scenario(etape("conclure", "M1", "REGULARISER_COMMANDE")))
    assert agent.traiter()["action"] == "ESCALADER"


def test_iban_jamais_transmis_au_modele():
    recus = []

    def espion(messages, schema):
        recus.extend(m["content"] for m in messages)
        return etape("lire_message", "M1")

    Agent(CAS["D08"], espion).traiter()
    assert "[IBAN masqué]" in "".join(recus)
    assert "FR76" not in "".join(recus)


def test_masquage_iban_compact():
    assert masquer_iban("RIB FR7600000000000000000000000 merci") == "RIB [IBAN masqué] merci"


def test_identifiants_de_messages_limites_a_la_liste():
    choix_offerts = []

    def espion(messages, schema):
        choix_offerts.append(schema["properties"]["message_id"]["enum"])
        return etape("lister_messages")

    Agent(CAS["D03"], espion).traiter()
    assert choix_offerts[0] == [""]
    assert choix_offerts[1] == ["", "M1", "M2"]
