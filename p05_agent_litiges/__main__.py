"""Évalue l'agent : uv run python -m p05_agent_litiges [mise_au_point|test]"""

import json
import sys
import time
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

from commun.llm import appeler_llm, modele
from p01_regles_factures.controle import Commande, Facture, Fournisseur, Reception

from .agent import Agent, Dossier, regle_fixe

DOSSIERS = Path(__file__).parent / "donnees" / "dossiers.json"
SORTIES = Path("sorties")


def construire(d: dict) -> Dossier:
    """Transforme une ligne du fichier en dossier complet."""
    quantite, prix = Decimal(d["quantite"]), Decimal(d["prix"])
    ht = quantite * prix
    facture = Facture(
        numero=f"FA-{d['id']}", fournisseur_id="F1", commande_id="C1", date=date(2026, 3, 10),
        quantite=quantite, prix_unitaire=prix, montant_ht=ht, taux_tva=Decimal("0.20"),
        montant_ttc=ht * Decimal("1.20") + Decimal(d.get("erreur_ttc", 0)),
        iban="IBAN-FICTIF-2" if d.get("iban_modifie") else "IBAN-FICTIF-1",
    )
    return Dossier(
        id=d["id"], facture=facture,
        commande=Commande("C1", "F1", Decimal(d["commande"][0]), Decimal(d["commande"][1])),
        receptions=[Reception("C1", date(2026, 3, 5), Decimal(q)) for q in d["recu"]],
        fournisseur=Fournisseur("F1", "Fournisseur fictif", "IBAN-FICTIF-1"),
        messages={i: dict(zip(("origine", "de", "objet", "texte"), m)) for i, m in d["messages"].items()},
        precedentes=[replace(facture, date=date(2026, 3, 6))] if d.get("doublon") else [],
    )


def main() -> None:
    lot = sys.argv[1] if len(sys.argv) > 1 else "test"
    lignes = [d for d in json.loads(DOSSIERS.read_text(encoding="utf-8")) if d["lot"] == lot]
    propositions, journal = [], []
    justes_agent = justes_regle = 0
    debut = time.perf_counter()
    for d in lignes:
        agent = Agent(construire(d), appeler_llm)
        proposition = agent.traiter()
        reference = regle_fixe(agent.motifs)
        justes_agent += proposition["action"] == d["attendu"]
        justes_regle += reference == d["attendu"]
        propositions.append(proposition)
        journal += agent.journal
        refus = sum(e["observation"].startswith("Conclusion refusée") for e in agent.journal)
        print(f"{d['id']}  attendu {d['attendu']}\n     agent {proposition['action']} "
              f"({len(agent.journal)} étapes, {refus} refus) | règle fixe {reference}\n"
              f"     {proposition['justification']}", flush=True)

    SORTIES.mkdir(exist_ok=True)
    (SORTIES / "p05_propositions.json").write_text(
        json.dumps(propositions, ensure_ascii=False, indent=2), encoding="utf-8")
    (SORTIES / "p05_journal.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in journal), encoding="utf-8")
    duree = (time.perf_counter() - debut) / len(lignes)
    print(f"\n{modele()}, lot {lot} : agent {justes_agent}/{len(lignes)}, "
          f"règle fixe {justes_regle}/{len(lignes)}, {duree:.0f} s par dossier")


if __name__ == "__main__":
    main()
