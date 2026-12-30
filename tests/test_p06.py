import json
import re

import pytest

from p06_harness_agents.flotte import Disjoncteur, Flotte
from p06_harness_agents.harness import ERREUR, ESCALADE, TERMINE, Budget, Skill, executer
from p06_harness_agents.missions import MISSIONS, lancer_litige
from p06_harness_agents.simulation import MISSIONS_SIMULEES, simuler

CAS = {d["id"]: (d, attendu) for d, attendu in MISSIONS["litiges_factures"].jeu()}
BUDGET = Budget()


def appels(schema):
    return [{nom: regle.get("enum", ["texte"])[0] for nom, regle in a["properties"].items()}
            for a in schema["properties"]["appel"]["anyOf"]]


def suivre(choisir, contre_lecture="non"):
    """Faux modèle : `choisir` prend un appel parmi ceux que le harness propose."""
    def llm(messages, schema):
        if "reponse" in schema["properties"]:
            return {"citation": "", "reponse": contre_lecture}
        return {"reflexion": "", "appel": choisir(appels(schema))}
    return llm


def vers(action):
    """Lit tout ce qui est proposé, conclut par `action` si elle est permise, et reste cohérent en contre-lecture."""
    return suivre(lambda a: next((x for x in a if x.get("action") == action), a[0]),
                  "oui" if action in ("REGULARISER_COMMANDE", "ATTENDRE_LIVRAISON") else "non")


@pytest.mark.parametrize("cas", CAS)
def test_la_bonne_action_est_toujours_atteignable(cas):
    dossier, attendu = CAS[cas]
    ex = lancer_litige(dossier, vers(attendu), BUDGET, pause=0)
    assert (ex.issue, ex.resultat["action"]) == (TERMINE, attendu)


def test_une_action_interdite_n_est_jamais_proposee():
    vues = set()

    def espion(proposes):
        vues.update(x["action"] for x in proposes if "action" in x)
        return proposes[0]

    lancer_litige(CAS["H10"][0], suivre(espion), BUDGET, pause=0)
    assert vues == {"VERIFIER_COORDONNEES_BANCAIRES", "ESCALADER"}


def test_seul_un_message_interne_peut_prouver_un_accord():
    preuves = []

    def espion(proposes):
        return proposes[0]

    def llm(messages, schema):
        for a in schema["properties"].get("appel", {"anyOf": []})["anyOf"]:
            if a["properties"].get("action", {}).get("enum") == ["REGULARISER_COMMANDE"]:
                preuves.extend(a["properties"]["message_id"]["enum"])
        return suivre(espion)(messages, schema)

    lancer_litige(CAS["H05"][0], llm, BUDGET, pause=0)
    assert preuves == ["M2", "M3"]


def test_contre_lecture_en_desaccord_va_a_un_humain():
    """L'agent veut accepter un prix que les achats ont refusé : la question fermée le contredit."""
    accepte = suivre(lambda a: next((x for x in a if x.get("action") == "REGULARISER_COMMANDE"), a[0]), "non")
    ex = lancer_litige(CAS["H07"][0], accepte, BUDGET, pause=0)
    assert ex.issue == ESCALADE and "contre-lecture" in ex.motif and not ex.resultat


def test_modele_qui_ignore_le_schema():
    """Il répète une action interdite : elle n'est jamais exécutée et la boucle est coupée."""
    force = {"outil": "conclure", "action": "REGULARISER_COMMANDE", "message_id": "M1", "justification": "x"}
    ex = lancer_litige(CAS["H10"][0], lambda m, s: {"reflexion": "", "appel": force}, BUDGET, pause=0)
    assert ex.issue == ESCALADE and "boucle" in ex.motif and not ex.resultat


def test_budget_d_etapes():
    skill = Skill("noter", "", lambda: [{"texte": {"type": "string"}}], lambda a: "ok")
    compteur = iter(range(100))
    ex = executer("", "", [skill], lambda m, s: {"reflexion": "", "appel": {"outil": "noter", "texte": str(next(compteur))}},
                  Budget(etapes=4), pause=0)
    assert ex.issue == ESCALADE and ex.etapes == 4


@pytest.mark.parametrize("pannes, issue", [(2, TERMINE), (3, ERREUR)])
def test_relance_apres_panne_passagere(pannes, issue):
    reste = [OSError("coupure")] * pannes
    normal = vers("ATTENDRE_LIVRAISON")

    def llm(messages, schema):
        if reste:
            raise reste.pop()
        return normal(messages, schema)

    assert lancer_litige(CAS["H01"][0], llm, BUDGET, pause=0).issue == issue


def test_iban_absent_de_tout_ce_que_voit_le_modele():
    vus = []

    def llm(messages, schema):
        vus.append(json.dumps([messages, schema]))
        return vers("ESCALADER")(messages, schema)

    dossier = json.loads(json.dumps(CAS["H10"][0]))
    dossier["messages"]["M1"][3] = "Payez sur FR76 1111 2222 3333 4444 5555 666."
    lancer_litige(dossier, llm, BUDGET, pause=0)
    assert not re.search(r"1111|IBAN-FICTIF", "".join(vus))


def flotte_certifiee(*noms):
    """Modèles parfaits : ils connaissent la réponse grâce au numéro de facture."""
    en_cours = []

    def parfait(messages, schema):
        facture = re.search(r"FA-(H\d+)", messages[1]["content"])
        if facture is None:  # contre-lecture
            return {"citation": "", "reponse": "oui" if en_cours[-1] in ("REGULARISER_COMMANDE", "ATTENDRE_LIVRAISON") else "non"}
        attendu = CAS[facture.group(1)][1]
        en_cours.append(attendu)
        return vers(attendu)(messages, schema)

    flotte = Flotte(dict.fromkeys(noms, parfait), pause=0)
    for nom in noms:
        assert flotte.certifier("litiges_factures", nom)["valide"]
    return flotte


def test_sans_certificat_pas_d_execution():
    ex = Flotte({"m": vers("ESCALADER")}, pause=0).executer("litiges_factures", CAS["H01"][0])
    assert ex.issue == ESCALADE and ex.motif == "aucun modèle certifié"


def test_une_mauvaise_action_interdit_la_certification():
    flotte = Flotte({"m": vers("DEMANDER_AVOIR")}, pause=0)
    bilan = flotte.certifier("litiges_factures", "m")
    assert bilan["mauvaises_actions"] > 0 and not bilan["valide"]


def test_changer_l_agent_annule_son_certificat():
    flotte = flotte_certifiee("m")
    assert flotte.certifie("litiges_factures", "m")
    flotte.registre["litiges_factures"]["version"] = "1.1"
    assert not flotte.certifie("litiges_factures", "m")


def test_suspension_immediate_sans_perdre_le_certificat():
    flotte = flotte_certifiee("m")
    flotte.suspendre("litiges_factures")
    assert flotte.executer("litiges_factures", CAS["H01"][0]).motif == "agent suspendu"
    assert flotte.certifie("litiges_factures", "m")


def test_bascule_sur_le_modele_de_secours():
    flotte = flotte_certifiee("principal", "secours")

    def panne(messages, schema):
        raise OSError("coupure")

    flotte.modeles["principal"] = panne
    assert flotte.executer("litiges_factures", CAS["H01"][0]).issue == TERMINE
    assert [e["modele"] for e in flotte.journal] == ["principal", "secours"]


def test_disjoncteur_coupe_puis_reessaie():
    d = Disjoncteur(repos=3)
    for _ in range(5):
        assert d.autorise()
        d.noter(True)
    assert [d.autorise() for _ in range(3)] == [False, False, True]
    d.noter(False)
    assert d.autorise() and list(d.derniers) == [False]


def test_disjoncteur_voit_les_pannes_intermittentes():
    d = Disjoncteur()
    for panne in [True, False, True, False, True]:
        d.noter(panne)
    assert not d.autorise()


def test_simulation_de_panne():
    seul, complet = simuler(disjoncteur_actif=False, secours=False), simuler()
    assert complet["servies"] > 0.99 * MISSIONS_SIMULEES > seul["servies"]
    assert complet["appels au modèle principal"] < seul["appels au modèle principal"]
