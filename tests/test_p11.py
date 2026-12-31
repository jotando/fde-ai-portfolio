import json

import pytest

from p11_agent_code_ci.__main__ import ICI, bilan, juger, verdict
from p11_agent_code_ci.agent import corriger
from p11_agent_code_ci.controle import analyser, essayer, pipeline

AVANT = "def f(x):\n    return x\n"


@pytest.mark.parametrize(("code", "motif"), [
    ("def f(x):\n    return x + 1\n", ""),
    ("import math\n\ndef f(x):\n    return math.floor(x)\n", ""),
    ("import os\n\ndef f(x):\n    return x\n", "module non autorisé"),
    ("def f(x):\n    from urllib import request\n    return x\n", "module non autorisé"),
    ("def f(x):\n    return open('a').read()\n", "nom interdit"),
    ("def f(x):\n    return __import__('os')\n", "nom interdit"),
    ("def f(x):\n    return x.__class__\n", "accès interdit"),
    ("def f(x, y=1):\n    return x\n", "signature modifiée"),
    ("def f(x):\n    return x\nf(1)\n", "instruction exécutée"),
    ("def f(x:\n", "code illisible"),
])
def test_analyse_avant_execution(code, motif):
    assert analyser(code, "f", AVANT).startswith(motif)
    assert bool(analyser(code, "f", AVANT)) == bool(motif)


def test_boucle_sans_fin_arretee(monkeypatch):
    monkeypatch.setattr("p11_agent_code_ci.controle.DELAI", 1)
    assert essayer("def f(x):\n    while True:\n        pass\n", "f", [[[1], 1]]) == "délai dépassé"


def test_la_non_regression_arrete_un_correctif_sur_mesure():
    code = "def f(x):\n    return 2 if x == 1 else 0\n"
    v = pipeline(code, "f", AVANT, [[[1], 2]], [[[5], 5]])
    assert not v.accepte
    assert v.etape == "non-régression"


def tickets():
    return json.loads((ICI / "donnees" / "test.json").read_text(encoding="utf-8"))


def test_l_agent_corrige_d_apres_le_retour_du_pipeline():
    t = tickets()[2]
    reponses = iter(["import requests\n" + t["code"], t["solution"]])
    recus = []

    def llm(messages, schema):
        recus.append(messages[-1]["content"])
        return {"code": next(reponses), "explication": ""}
    p = corriger(t, llm)
    assert p.verdict.accepte
    assert p.essais == 2
    assert "requests" in recus[1]


def test_une_reponse_illisible_est_un_essai_perdu():
    def llm(messages, schema):
        raise ValueError
    p = corriger(tickets()[0], llm)
    assert not p.verdict.accepte
    assert p.essais == 3


def test_l_agent_ne_voit_ni_les_essais_caches_ni_la_solution():
    vus = []

    def llm(messages, schema):
        vus.append(json.dumps(messages, ensure_ascii=False))
        return {"code": "", "explication": ""}
    for t in tickets():
        vus.clear()
        corriger(t, llm)
        if t["solution"]:
            assert t["solution"] not in vus[-1]
            assert json.dumps(t["caches"]) not in vus[-1]


def test_solutions_de_reference_et_bilan():
    lot = [t for t in tickets() if t["solution"]][:3]
    assert all(juger(t["solution"], t) == "juste" and juger(t["code"], t) == "faux" for t in lot)
    faits = [corriger(t, lambda m, s, t=t: {"code": t["solution"], "explication": ""}) for t in lot]
    assert bilan(faits, lot)["Pipeline complet, 3 essais"]["juste"] == 3


def test_verdict_selon_le_sens_du_critere():
    lignes = verdict({"tickets_resolus": 0.6, "correctifs_faux": 0}, {"tickets_resolus_min": 0.7, "correctifs_faux_max": 0})
    assert [x[3] for x in lignes] == [False, True]
