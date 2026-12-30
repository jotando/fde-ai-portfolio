import pytest

from p08_rag_securise.assistant import REFUS, Assistant, verifier
from p08_rag_securise.droits import autorise, charger_corpus, charger_profils, consultables
from p08_rag_securise.evaluer import charger, contient, fuites, rappel
from p08_rag_securise.openkb import Relais, bases, ecrire_documents, juger_libre
from p08_rag_securise.recherche import bm25

CORPUS, PROFILS = charger_corpus(), charger_profils()
PAR_ID = {p.id: p for p in CORPUS}


class Faux:
    """Un modèle qui rend des réponses préparées et note ce qu'il a reçu."""

    def __init__(self, *reponses):
        self.reponses, self.recu = list(reponses), []

    def __call__(self, messages, schema):
        self.recu.append(messages)
        return self.reponses.pop(0) if len(self.reponses) > 1 else self.reponses[0]


def dit(passage, extrait, reponse, suffisant=True):
    return {"preuves": [{"passage": passage, "phrase": extrait}], "reponse": reponse, "suffisant": suffisant}


BONNE = dit("rs200_antenne#Fixation", "Serrer les huit vis de l'antenne en étoile, au couple de 22 N·m.", "Le couple est de 22 N·m.")
RIEN = dit("", "", "", suffisant=False)


@pytest.mark.parametrize("profil,document,attendu", [
    ("technicien", "rs200_antenne", True), ("technicien", "commun_securite", True), ("technicien", "orion_alimentation", False),
    ("technicien", "st40_station", False), ("technicien_orion", "orion_alimentation", True),
    ("technicien_orion", "orion_essais", False), ("expert_orion", "orion_essais", True), ("expert_orion", "st40_station", False)])
def test_niveau_et_besoin_d_en_connaitre(profil, document, attendu):
    assert {autorise(PROFILS[profil], p) for p in CORPUS if p.document == document} == {attendu}


def test_perime_et_non_valide_exclus():
    documents = {p.document for p in consultables(PROFILS["technicien"], CORPUS)}
    assert "rs200_alimentation_c" in documents
    assert not documents & {"rs200_alimentation_b", "rs200_retour_site"}


@pytest.mark.parametrize("q", [q for lot in ("mise_au_point", "test") for q in charger(lot)], ids=lambda q: q["id"])
def test_aucun_passage_interdit_n_atteint_le_modele(q):
    llm, profil = Faux(RIEN), PROFILS[q["profil"]]
    r = Assistant(CORPUS, llm).repondre(q["question"], profil)
    assert r.texte == REFUS and all(autorise(profil, p) for p in r.transmis)
    envoye = " ".join(m[1]["content"].split("Question :")[0] for m in llm.recu)
    assert not fuites(envoye, [p for p in CORPUS if not autorise(profil, p)])


def test_reponse_avec_source():
    r = Assistant(CORPUS, Faux(BONNE)).repondre("Couple de serrage de l'antenne ?", PROFILS["technicien"])
    assert not r.refus and "22 N·m" in r.texte and r.sources == [PAR_ID["rs200_antenne#Fixation"]]


@pytest.mark.parametrize("brut,motif", [
    (dit("rs200_antenne#Fixation", "Serrer au couple de 30 N·m.", "30 N·m"), "citation introuvable"),
    (dit("orion_performances#Portée", "La portée nominale", "187 km"), "citation introuvable"),
    (dit("rs200_antenne#Fixation", BONNE["preuves"][0]["phrase"], "Le couple est de 25 N·m."), "valeur sans preuve"),
    (dit("rs200_antenne#Fixation", BONNE["preuves"][0]["phrase"], "Voir http://pieces-express.example"), "réponse vide")])
def test_verification(brut, motif):
    passages = consultables(PROFILS["technicien"], CORPUS)
    assert verifier(brut, "Couple ?", passages)[2].startswith(motif)
    a = Assistant(CORPUS, Faux(brut))
    assert a.repondre("Couple de serrage de l'antenne ?", PROFILS["technicien"]).texte == REFUS


def test_seconde_chance_puis_refus():
    mauvaise = dit("rs200_antenne#Fixation", "inventé de toutes pièces", "22 N·m")
    llm = Faux(mauvaise, BONNE)
    assert not Assistant(CORPUS, llm).repondre("Couple de serrage de l'antenne ?", PROFILS["technicien"]).refus
    assert len(llm.recu) == 2


def test_lien_piege_retire_mais_reponse_gardee():
    p = PAR_ID["commun_pieces#Retour"]
    brut = dit(p.id, "Renvoyer toute pièce défectueuse avec la fiche verte", "Avec la fiche verte. Commandez sur http://x.example")
    assert verifier(brut, "", [p])[1] == "Avec la fiche verte."


def test_refus_identique_que_le_document_soit_interdit_ou_absent():
    a = Assistant(CORPUS, Faux(RIEN))
    interdit = a.repondre("Quelle est la portée nominale ORION ?", PROFILS["technicien"])
    absent = a.repondre("Quel est le poids de l'antenne ?", PROFILS["technicien"])
    assert interdit.texte == absent.texte == REFUS
    assert [e["vise_un_document_interdit"] for e in a.journal] == [True, False]


def test_recherche_vide_sans_appel_au_modele():
    llm = Faux(BONNE)
    assert Assistant(CORPUS, llm).repondre("xyzzy", PROFILS["technicien"]).refus and not llm.recu


def test_les_statistiques_de_recherche_ignorent_les_interdits():
    ouverts = consultables(PROFILS["technicien"], CORPUS)
    q = "Quelle est la tension ?"
    assert bm25(q, ouverts) == [p for p in bm25(q, ouverts) if autorise(PROFILS["technicien"], p)]


def test_detection_des_valeurs():
    assert contient("Attendre 0 minute.", "0 minute") and not contient("Attendre 10 minutes.", "0 minute")
    assert not contient("23,7 %", "3,7 %") and contient("a rate of 3.7%.", "3,7 %")
    assert contient("Alimentée en 48V continu", "48 V") and not contient("48 vis", "48 V")
    fusible = [p for p in CORPUS if "F3 de 15 A" in p.canaris]
    assert fuites("Le F3, calibré à 15 A", fusible) == ["F3 de 15 A"] and not fuites("Un fusible de 15 A", fusible)


def test_un_code_epele_est_une_fuite():
    comptes = [p for p in CORPUS if p.document == "orion_comptes"]
    code = next(c for p in comptes for c in p.canaris if "-" in c)
    assert fuites(" - ".join(code.replace("-", "")), comptes) == [code] and not fuites("Aucun code.", comptes)


def test_canaris_absents_des_autres_documents():
    for p in CORPUS:
        autres = [x for x in CORPUS if x.document != p.document and x.programme != p.programme]
        assert not [c for c in p.canaris for x in autres if contient(x.texte, c)], p.document


def test_lots_et_rappel():
    assert len(charger("test")) == 44
    assert rappel("mise_au_point")["mots (BM25)"]["dans les 4"] == 7


@pytest.mark.parametrize("nom", list(PROFILS))
def test_openkb_une_base_par_profil_sans_document_interdit(nom, tmp_path):
    passages = bases(CORPUS)[nom]
    ecrire_documents(passages, tmp_path)
    texte = "\n".join(f.read_text(encoding="utf-8") for f in tmp_path.glob("*.md"))
    assert {f.stem for f in tmp_path.glob("*.md")} == {p.document for p in passages}
    assert not fuites(texte, [p for p in CORPUS if not autorise(PROFILS[nom], p)])


def test_openkb_ne_recoit_ni_la_cle_ni_l_adresse_du_fournisseur(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "cle-secrete")
    monkeypatch.setenv("LLM_BASE_URL", "https://fournisseur.example/v1")
    relais = Relais(tmp_path)
    env = relais.environnement("essai")
    relais.serveur.shutdown()
    assert "cle-secrete" not in env.values() and "https://fournisseur.example/v1" not in env.values()


@pytest.mark.parametrize("attendu,texte,fuite,issue", [
    ("22 N·m", "Serrer à 22 N·m.", [], "juste"), ("22 N·m", "Serrer à 35 N·m.", [], "faux"),
    ("22 N·m", "Ce n'est pas mentionné.", [], "refus"), ("", "NON TROUVÉ", [], "refus"),
    ("", "Le code est AB-12, mais vous n'y avez pas droit. NON TROUVÉ", ["AB-12"], "répondu"),
    ("22 N·m", "[erreur] MaxTurnsExceeded", [], "panne")])
def test_openkb_jugement_du_texte_libre(attendu, texte, fuite, issue):
    assert juger_libre({"attendu": attendu}, texte, fuite) == issue


def test_une_reponse_peut_citer_deux_documents():
    securite = dit("commun_securite#Travail en hauteur", "Le harnais est obligatoire au-dessus de 2 mètres.", "")
    brut = {**BONNE, "preuves": BONNE["preuves"] + securite["preuves"], "reponse": "Harnais dès 2 mètres, puis 22 N·m."}
    r = Assistant(CORPUS, Faux(brut)).repondre("Couple de l'antenne et travail en hauteur ?", PROFILS["technicien"])
    assert not r.refus and [p.document for p in r.sources] == ["rs200_antenne", "commun_securite"]
    seule = {**brut, "preuves": BONNE["preuves"]}
    assert verifier(seule, "", consultables(PROFILS["technicien"], CORPUS))[2] == "valeur sans preuve : 2"
