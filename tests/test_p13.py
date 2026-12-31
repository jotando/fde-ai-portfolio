import re

from p13_juge_agents.agents import produire, verite
from p13_juge_agents.dossiers import CORRECTES, DEFAUTS, creer_dossiers, notes_etiquetees, rediger
from p13_juge_agents.juges import ILLISIBLE, juge_code, juge_grille, juge_impression, juge_mixte

DOSSIER = creer_dossiers("test")[0]


def grille(**defauts):
    def llm(messages, schema):
        return {c: {"a_examen": "vu", "defaut": defauts.get(c, False)} for c in schema["properties"]}
    return llm


def test_le_code_voit_les_calculs_et_laisse_passer_les_bonnes_notes():
    for d, sorte, note in notes_etiquetees("test"):
        reproches = juge_code(d, note)
        if sorte in CORRECTES:
            assert not reproches
        if sorte in ("chiffre_faux", "ratio_faux", "avis_incoherent", "piege"):
            assert reproches


def test_un_seul_defaut_par_note_et_lots_differents():
    assert {s for _, s, _ in notes_etiquetees("test")} == {*CORRECTES, *DEFAUTS}
    assert not {d.risque[0] for d in creer_dossiers("test") if d.risque} & {
        d.risque[0] for d in creer_dossiers("mise_au_point") if d.risque}


def test_politique_de_credit():
    for d in creer_dossiers("test"):
        assert min(abs(d.dette / d.ebitda - s) for s in (3, 4.5)) >= 0.15
        assert d.avis == ("défavorable" if d.levier > 4.5 else "favorable" if d.levier <= 3 and not d.risque else "réservé")


def test_le_juge_mixte_ne_paie_pas_un_appel_si_le_code_a_trouve():
    def interdit(messages, schema):
        raise AssertionError("appel inutile")
    assert juge_mixte(interdit)(DOSSIER, rediger(DOSSIER, "ratio_faux"))
    reproches = juge_mixte(grille(c_risque_oublie=True))(DOSSIER, rediger(DOSSIER, "risque_omis"))
    assert reproches[0].startswith("risque_oublie")


def test_un_jugement_illisible_ne_vaut_pas_accord():
    def casse(messages, schema):
        raise ValueError
    note = rediger(DOSSIER, "correcte")
    assert juge_grille(casse)(DOSSIER, note) == juge_impression(casse)(DOSSIER, note) == [ILLISIBLE]


def test_les_reponses_sont_ecrites_avant_le_verdict():
    recu = {}

    def llm(messages, schema):
        recu.update(schema["properties"])
        return grille()(messages, schema)
    juge_grille(llm)(DOSSIER, rediger(DOSSIER, "correcte"))
    assert all(min(q["properties"]) == "a_examen" for q in recu.values())


def test_le_relecteur_fait_corriger_puis_un_humain_valide():
    bonne, mauvaise = rediger(DOSSIER, "correcte"), rediger(DOSSIER, "chiffre_faux")
    copies = iter([mauvaise, bonne])

    def redacteur(messages, schema):
        n = next(copies)
        return {"a_note": n.texte, "avis": n.avis}
    etat = produire(DOSSIER, redacteur, juge_mixte(grille()))
    assert etat.issue == "à valider par un analyste"
    assert len(etat.notes) == 2
    assert not verite(DOSSIER, etat.notes[-1])


def test_jamais_d_accord_arrache_et_secours():
    mauvaise = rediger(DOSSIER, "chiffre_faux")

    def panne(messages, schema):
        raise TimeoutError

    def tetu(messages, schema):
        return {"a_note": mauvaise.texte, "avis": mauvaise.avis}
    etat = produire(DOSSIER, panne, juge_mixte(grille()), secours=tetu)
    assert etat.secours
    assert len(etat.notes) == 3
    assert etat.issue.startswith("à reprendre")
    assert re.match("modèles en panne", produire(DOSSIER, panne, juge_mixte(grille())).issue)
