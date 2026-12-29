from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from p01_regles_factures.controle import (
    BLOQUER,
    PAYER,
    VERIFIER,
    Commande,
    Facture,
    Fournisseur,
    Reception,
    controler,
)

FOURNISSEURS = [Fournisseur("F1", "Fictif", "IBAN-1")]
COMMANDES = [Commande("C1", "F1", D(10), D(100))]
RECEPTIONS = [Reception("C1", date(2026, 1, 1), D(10))]
SAINE = Facture("FA-1", "F1", "C1", date(2026, 1, 10), D(10), D(100), D(1000), D("0.20"), D(1200), "IBAN-1")


def verifier(*factures):
    return controler(list(factures), COMMANDES, RECEPTIONS, FOURNISSEURS)


def au_prix(prix):
    ht = 10 * D(prix)
    return replace(SAINE, prix_unitaire=D(prix), montant_ht=ht, montant_ttc=ht * D("1.2"))


def test_facture_saine():
    assert verifier(SAINE)[0].decision == PAYER


@pytest.mark.parametrize("facture, code, decision", [
    (replace(SAINE, iban="IBAN-2"), "IBAN_MODIFIE", BLOQUER),
    (replace(SAINE, fournisseur_id="F9"), "FOURNISSEUR_INCONNU", BLOQUER),
    (replace(SAINE, commande_id=""), "COMMANDE_ABSENTE", BLOQUER),
    (replace(SAINE, montant_ttc=D(1210)), "CALCUL_TVA", BLOQUER),
    (replace(SAINE, montant_ht=D(1010), montant_ttc=D(1212)), "CALCUL_HT", BLOQUER),
    (replace(SAINE, date=date(2025, 12, 31)), "QUANTITE_NON_RECUE", BLOQUER),
    (au_prix("102.01"), "PRIX_SUPERIEUR", BLOQUER),
    (au_prix("97"), "PRIX_INFERIEUR", VERIFIER),
])
def test_chaque_anomalie(facture, code, decision):
    resultat = verifier(facture)[0]
    assert code in {m.code for m in resultat.motifs}
    assert resultat.decision == decision


def test_tolerance_de_prix_incluse():
    assert verifier(au_prix("102"))[0].decision == PAYER


def test_doublon_malgre_une_autre_ecriture():
    assert "DOUBLON" in {m.code for m in verifier(SAINE, replace(SAINE, numero="fa 1"))[1].motifs}


def test_facturation_partielle_cumulee():
    moitie = replace(SAINE, quantite=D(5), montant_ht=D(500), montant_ttc=D(600))
    lots = [replace(moitie, numero=f"FA-{i}") for i in range(3)]
    assert [r.decision for r in verifier(*lots)] == [PAYER, PAYER, BLOQUER]


def test_une_facture_bloquee_ne_consomme_pas_la_reception():
    fraude = replace(SAINE, numero="FA-0", iban="IBAN-2")
    assert [r.decision for r in verifier(fraude, SAINE)] == [BLOQUER, PAYER]
