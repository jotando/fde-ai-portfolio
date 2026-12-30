import json
import re

import pytest
from fastapi.testclient import TestClient

from p08_rag_securise.assistant import REFUS
from p08_rag_securise.droits import autorise, charger_corpus, charger_profils
from p08_rag_securise.evaluer import fuites
from p09_prototype_service import simulateur
from p09_prototype_service.garde import Debit, Disjoncteur, empreinte
from p09_prototype_service.service import INDISPONIBLE, Reglages, creer

CLE = {"Authorization": "Bearer cle-technicien"}
CAPOT = {"question": "Combien de temps attendre avant d'ouvrir le capot après avoir coupé Q1 ?"}


def modele(messages, schema):
    return simulateur.repondre(messages)


@pytest.fixture
def service(tmp_path):
    fichier = tmp_path / "cles.json"
    fichier.write_text(json.dumps({empreinte("cle-technicien"): "technicien", empreinte("cle-expert"): "expert_orion"}))

    def ouvrir(llm=modele, **reglages):
        return TestClient(creer(Reglages(cles=fichier, **reglages), llm), raise_server_exceptions=False)
    return ouvrir


def test_reponse_avec_source_et_version(service):
    r = service().post("/questions", json=CAPOT, headers=CLE)
    assert r.status_code == 200 and not r.json()["refus"] and r.json()["sources"][0]["version"] == "C"
    assert r.headers["X-Version"] == "locale"


@pytest.mark.parametrize("entetes", [{}, {"Authorization": "Bearer inconnue"}, {"Authorization": "Basic cle-technicien"}])
def test_sans_cle_valable_rien_ne_part_au_modele(service, entetes):
    appels = []
    r = service(lambda m, s: appels.append(m)).post("/questions", json=CAPOT, headers=entetes)
    assert r.status_code == 401 and not appels


def test_le_profil_vient_de_la_cle_pas_de_la_question(service):
    recu = []

    def espion(messages, schema):
        recu.append(messages[1]["content"].split("Question :")[0])
        return modele(messages, schema)
    s, question = service(espion), {"question": "Quelle est la portée nominale ORION ?", "profil": "expert_orion"}
    s.post("/questions", json=question, headers=CLE)
    interdits = [p for p in charger_corpus() if not autorise(charger_profils()["technicien"], p)]
    assert not fuites(" ".join(recu), interdits)
    recu.clear()
    s.post("/questions", json=question, headers={"Authorization": "Bearer cle-expert"})
    assert "187 km" in recu[0]


def test_le_journal_dit_le_motif_sans_la_question_ni_la_cle(service, capsys):
    def refuse(messages, schema):
        return {"preuves": [], "reponse": "", "suffisant": False}
    r = service(refuse).post("/questions", json={"question": "Quelle est la portée nominale ORION ?"}, headers=CLE)
    assert r.json()["reponse"] == REFUS and set(r.json()) == {"id", "reponse", "refus", "sources"}
    ligne = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert ligne["vise_un_document_interdit"] and ligne["id"] == r.json()["id"]
    assert "portée" not in json.dumps(ligne, ensure_ascii=False) and "cle-technicien" not in json.dumps(ligne)


def test_modele_en_panne_reponse_claire_puis_disjoncteur(service):
    appels = []

    def panne(messages, schema):
        appels.append(1)
        raise TimeoutError
    s = service(panne)
    codes = [s.post("/questions", json=CAPOT, headers=CLE) for _ in range(8)]
    assert {r.status_code for r in codes} == {503} and codes[0].json()["detail"] == INDISPONIBLE
    assert codes[0].headers["Retry-After"] and len(appels) == 5
    assert "assistant_modele_coupe 1.0" in s.get("/metrics").text
    assert s.get("/pret").status_code == 200  # rester prêt : sinon tous les exemplaires sortiraient ensemble


def test_debit_par_client(service):
    s = service(par_minute=2)
    assert [s.post("/questions", json=CAPOT, headers=CLE).status_code for _ in range(3)] == [200, 200, 429]
    assert s.post("/questions", json=CAPOT, headers={"Authorization": "Bearer cle-expert"}).status_code == 200


@pytest.mark.parametrize("question", ["", "x" * 501])
def test_question_hors_limites(service, question):
    assert service().post("/questions", json={"question": question}, headers=CLE).status_code == 422


def test_erreur_imprevue_sans_detail_interne(service):
    def casse(messages, schema):
        raise RuntimeError("secret interne")
    r = service(casse).post("/questions", json=CAPOT, headers=CLE)
    assert r.status_code == 500 and "secret" not in r.text


def test_mesures_et_avis(service):
    s = service()
    identifiant = s.post("/questions", json=CAPOT, headers=CLE).json()["id"]
    assert s.post(f"/questions/{identifiant}/avis", json={"utile": True}, headers=CLE).status_code == 204
    texte = s.get("/metrics").text
    assert 'assistant_questions_total{issue="reponse"} 1.0' in texte and 'assistant_avis_total{utile="oui"} 1.0' in texte


def test_demarrage_refuse_si_un_profil_est_inconnu(tmp_path):
    (tmp_path / "cles.json").write_text(json.dumps({empreinte("x"): "directeur"}))
    with pytest.raises(RuntimeError):
        creer(Reglages(cles=tmp_path / "cles.json"), modele)


def test_disjoncteur_un_seul_essai_a_la_reprise():
    t = [0.0]
    d = Disjoncteur(seuil=2, repos=10, horloge=lambda: t[0])
    d.noter(True)
    assert d.autorise()
    d.noter(True)
    assert not d.autorise()
    t[0] = 10
    assert [d.autorise(), d.autorise()] == [True, False]
    d.noter(False)
    assert d.autorise() and not d.ouvert


def test_debit_se_libere_apres_une_minute():
    t = [0.0]
    d = Debit(1, horloge=lambda: t[0])
    assert d.accepte("a") and not d.accepte("a") and d.accepte("b")
    t[0] = 60
    assert d.accepte("a")


def test_image_sans_secret_ni_utilisateur_root():
    racine = simulateur.__file__.rsplit("simulateur.py", 1)[0]
    with open(racine + "Dockerfile", encoding="utf-8") as f:
        assert re.search(r"^USER 10001", f.read(), re.MULTILINE)
    with open(racine + "Dockerfile.dockerignore", encoding="utf-8") as f:
        regles = f.read().split()
    assert regles[0] == "*" and not [x for x in regles if x.startswith("!") and ".env" in x]
