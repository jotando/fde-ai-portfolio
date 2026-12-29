from datetime import date

from p04_genai_appels_offres.qualification import decider, extraire

AVIS = "Surveillance des navires. Montant : 300 000 euros. Offres avant le 27 avril 2026. ISO 27001 exigée. Durée : 12 mois."
JUSTE = {
    "domaine": ("surveillance_maritime", "Surveillance des navires"),
    "budget_eur": (300000, "Montant : 300 000 euros"),
    "date_limite": ("2026-04-27", "Offres avant le 27 avril 2026"),
    "duree_mois": (12, "Durée : 12 mois"),
    "certifications": ([{"nom": "ISO 27001", "obligatoire": True}], "ISO 27001 exigée"),
}
JOUR = date(2026, 2, 2)


def faux_llm(**changements):
    reponse = {n: {"valeur": v, "citation": c} for n, (v, c) in {**JUSTE, **changements}.items()}
    return lambda messages, schema: reponse


def test_extraction_prouvee_puis_go():
    valeurs, rejets = extraire(AVIS, faux_llm())
    assert not rejets
    assert decider(valeurs, rejets, JOUR)[0] == "GO"


def test_citation_inventee_rejetee():
    valeurs, rejets = extraire(AVIS, faux_llm(budget_eur=(900000, "Montant : 900 000 euros")))
    assert valeurs["budget_eur"] is None and rejets == ["budget_eur"]
    assert decider(valeurs, rejets, JOUR)[0] == "A_COMPLETER"


def test_date_incoherente_avec_sa_citation_rejetee():
    _, rejets = extraire(AVIS, faux_llm(date_limite=("2026-05-12", "Offres avant le 27 avril 2026")))
    assert rejets == ["date_limite"]


def test_certification_souhaitee_ignoree():
    souhaitee = ([{"nom": "ISO 27001", "obligatoire": False}], "ISO 27001 exigée")
    assert extraire(AVIS, faux_llm(certifications=souhaitee))[0]["certifications"] == []


def test_delai_trop_court():
    valeurs, rejets = extraire(AVIS, faux_llm())
    assert decider(valeurs, rejets, date(2026, 4, 20))[0] == "NO_GO"
