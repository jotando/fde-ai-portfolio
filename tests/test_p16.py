from collections import Counter

import pytest

from p16_inference_partagee.simulation import CONFIG, Attente, Demande, attentes, resumer, simuler, trafic


def demande(service="santé", interactive=True):
    return Demande(service, interactive, 0, 100, 100)


def test_file_unique_sert_dans_l_ordre():
    a = Attente("file unique")
    premiere, seconde = demande(interactive=False), demande()
    a.ajouter(premiere)
    a.ajouter(seconde)
    assert a.suivante(Counter(), 32, 32) is premiere


def test_priorite_sert_l_interactif_et_garde_une_reserve():
    a = Attente("priorité")
    fond, humain = demande(interactive=False), demande()
    a.ajouter(fond)
    a.ajouter(humain)
    assert a.suivante(Counter(), 32, 32) is humain
    assert a.suivante(Counter(), 8, 32) is None
    assert a.suivante(Counter(), 9, 32) is fond


def test_partage_sert_le_service_qui_occupe_le_moins():
    a = Attente("partage")
    bruyant, discret = demande("écoles"), demande("santé")
    a.ajouter(bruyant)
    a.ajouter(discret)
    assert a.suivante(Counter({(True, "écoles"): 5}), 10, 32) is discret


def test_trafic_reproductible():
    assert [d.arrivee for d in trafic("lot", 1)] == [d.arrivee for d in trafic("lot", 1)]
    assert sum(not d.interactive for d in trafic("lot", 1)) == CONFIG["lot"]["documents"]


@pytest.mark.parametrize("politique", ["file unique", "partage"])
def test_aucune_demande_perdue_malgre_la_panne(politique):
    # Seules les demandes des dernières secondes peuvent rester en cours à la fin de l'heure.
    perdues = [d for d in simuler(politique, "panne", 2, 1) if d.fin is None and d.arrivee < 3500]
    assert perdues == []


def test_jamais_servie_compte_comme_une_longue_attente():
    assert attentes([demande()]) == [3600]


def test_le_partage_protege_du_programme_emballe():
    assert resumer("priorité", "emballement", 2, 1)["tenue"] < 0.8
    assert resumer("partage", "emballement", 2, 1)["tenue"] > 0.95
