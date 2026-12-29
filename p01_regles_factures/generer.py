"""Génère un jeu de factures fictif et reproductible, avec anomalies injectées et connues."""

import csv
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

DOSSIER = Path(__file__).parent / "donnees"
ANOMALIES = [
    "DOUBLON", "FOURNISSEUR_INCONNU", "IBAN_MODIFIE", "CALCUL_HT", "CALCUL_TVA",
    "COMMANDE_ABSENTE", "PRIX_SUPERIEUR", "PRIX_INFERIEUR", "QUANTITE_NON_RECUE",
]
CENT = Decimal("0.01")


def ecrire(nom: str, lignes: list[dict]) -> None:
    with open(DOSSIER / nom, "w", newline="", encoding="utf-8") as fichier:
        redacteur = csv.DictWriter(fichier, fieldnames=list(lignes[0]), lineterminator="\n")
        redacteur.writeheader()
        redacteur.writerows(lignes)


def generer(n: int = 300, graine: int = 7) -> None:
    alea = random.Random(graine)
    fournisseurs = [
        {"id": f"F{i:03}", "nom": f"Fournisseur fictif {i:02}", "iban": f"IBAN-FICTIF-{i:04}"}
        for i in range(1, 26)
    ]
    commandes, receptions, factures, attendus = [], [], [], []

    for i in range(1, n + 1):
        anomalie = alea.choice(ANOMALIES) if alea.random() < 0.2 else ""
        if anomalie == "DOUBLON" and not factures:
            anomalie = ""
        fournisseur = alea.choice(fournisseurs)
        quantite = alea.randint(2, 200)
        prix = Decimal(alea.randint(500, 90000)) / 100
        jour = date(2026, 1, 5) + timedelta(days=i // 2)

        if anomalie == "DOUBLON":
            facture = dict(alea.choice([f for f, a in zip(factures, attendus) if not a["anomalie"]]))
            facture["numero"] = facture["numero"].replace("-", " ").lower()
            facture["date"] = jour.isoformat()
            factures.append(facture)
            attendus.append({"ligne": i, "anomalie": anomalie})
            continue

        commande_id = f"CDE{i:05}"
        commandes.append({"id": commande_id, "fournisseur_id": fournisseur["id"],
                          "quantite": quantite, "prix_unitaire": prix})
        recu = quantite if anomalie != "QUANTITE_NON_RECUE" else quantite // 2
        receptions.append({"commande_id": commande_id,
                           "date": (jour - timedelta(days=alea.randint(1, 20))).isoformat(),
                           "quantite": recu})

        # Bruit normal : un prix peut bouger jusqu'à 1 % sans être une anomalie.
        facteur = Decimal(str(round(alea.uniform(0.99, 1.01), 4)))
        if anomalie == "PRIX_SUPERIEUR":
            facteur = Decimal(str(round(alea.uniform(1.04, 1.25), 4)))
        elif anomalie == "PRIX_INFERIEUR":
            facteur = Decimal(str(round(alea.uniform(0.75, 0.96), 4)))
        prix_facture = (prix * facteur).quantize(CENT)
        ht = quantite * prix_facture
        if anomalie == "CALCUL_HT":
            ht += Decimal(alea.randint(100, 9000)) / 100
        ttc = (ht * Decimal("1.20")).quantize(CENT)
        if anomalie == "CALCUL_TVA":
            ttc += Decimal(alea.randint(100, 9000)) / 100

        factures.append({
            "numero": f"FA-2026-{i:04}",
            "fournisseur_id": "F999" if anomalie == "FOURNISSEUR_INCONNU" else fournisseur["id"],
            "commande_id": "" if anomalie == "COMMANDE_ABSENTE" else commande_id,
            "date": jour.isoformat(), "quantite": quantite, "prix_unitaire": prix_facture,
            "montant_ht": ht, "taux_tva": "0.20", "montant_ttc": ttc,
            "iban": "IBAN-FICTIF-9999" if anomalie == "IBAN_MODIFIE" else fournisseur["iban"],
        })
        attendus.append({"ligne": i, "anomalie": anomalie})

    DOSSIER.mkdir(exist_ok=True)
    for nom, lignes in [("fournisseurs", fournisseurs), ("commandes", commandes),
                        ("receptions", receptions), ("factures", factures), ("attendus", attendus)]:
        ecrire(f"{nom}.csv", lignes)


if __name__ == "__main__":
    generer()
