"""Contrôle le jeu de données : uv run python -m p01_regles_factures"""

import csv
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from .controle import BLOQUER, PAYER, Commande, Facture, Fournisseur, Reception, controler

DONNEES = Path(__file__).parent / "donnees"
SORTIE = Path("sorties/p01_controle.csv")
CONVERTIR = {date: date.fromisoformat, Decimal: Decimal, str: str}


def lire(nom: str) -> list[dict]:
    with open(DONNEES / f"{nom}.csv", encoding="utf-8") as fichier:
        return list(csv.DictReader(fichier))


def charger(nom: str, classe: type) -> list:
    types = classe.__annotations__
    return [classe(**{k: CONVERTIR[types[k]](v) for k, v in ligne.items()}) for ligne in lire(nom)]


def main() -> None:
    resultats = controler(
        charger("factures", Facture), charger("commandes", Commande),
        charger("receptions", Reception), charger("fournisseurs", Fournisseur),
    )
    SORTIE.parent.mkdir(exist_ok=True)
    with open(SORTIE, "w", newline="", encoding="utf-8-sig") as fichier:
        redacteur = csv.writer(fichier, delimiter=";")
        redacteur.writerow(["facture", "montant_ttc", "decision", "motifs"])
        for r in resultats:
            redacteur.writerow([r.facture.numero, r.facture.montant_ttc, r.decision,
                                " | ".join(m.explication for m in r.motifs)])

    decisions = Counter(r.decision for r in resultats)
    bloque = sum(r.facture.montant_ttc for r in resultats if r.decision == BLOQUER)
    print(f"{len(resultats)} factures contrôlées : {dict(decisions)}")
    print(f"Sans intervention humaine : {decisions[PAYER] / len(resultats):.0%}")
    print(f"Montant TTC bloqué avant paiement : {bloque:,.2f} EUR")
    for code, nombre in Counter(m.code for r in resultats for m in r.motifs).most_common():
        print(f"  {nombre:3}  {code}")

    attendus = [ligne["anomalie"] for ligne in lire("attendus")]
    paires = list(zip(resultats, attendus, strict=True))
    anormales = [(r, a) for r, a in paires if a]
    detectees = sum(a in {m.code for m in r.motifs} for r, a in anormales)
    fausses_alertes = sum(bool(r.motifs) for r, a in paires if not a)
    print(f"Anomalies injectées retrouvées : {detectees}/{len(anormales)}")
    print(f"Fausses alertes : {fausses_alertes}/{len(paires) - len(anormales)} factures saines")
    print(f"Détail : {SORTIE}")


if __name__ == "__main__":
    main()
