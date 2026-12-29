import os

from commun.llm import charger_env


def test_env_lu_sans_ecraser_l_existant(tmp_path, monkeypatch):
    fichier = tmp_path / ".env"
    fichier.write_text('# note\nTEST_A="depuis_fichier"\nTEST_B=depuis_fichier\n', encoding="utf-8")
    monkeypatch.setenv("TEST_A", "")
    monkeypatch.delenv("TEST_A")
    monkeypatch.setenv("TEST_B", "existant")
    charger_env(fichier)
    assert os.environ["TEST_A"] == "depuis_fichier"
    assert os.environ["TEST_B"] == "existant"
