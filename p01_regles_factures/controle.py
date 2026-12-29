"""Contrôle des factures fournisseurs par règles : facture <-> commande <-> réception."""

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

TOLERANCE_PRIX = Decimal("0.02")  # écart de prix unitaire accepté : 2 %
TOLERANCE_ARRONDI = Decimal("0.05")  # écart de calcul accepté, en euros

BLOQUER, VERIFIER, PAYER = "BLOQUER", "VERIFIER", "PAYER"


@dataclass(frozen=True)
class Fournisseur:
    id: str
    nom: str
    iban: str


@dataclass(frozen=True)
class Commande:
    id: str
    fournisseur_id: str
    quantite: Decimal
    prix_unitaire: Decimal


@dataclass(frozen=True)
class Reception:
    commande_id: str
    date: date
    quantite: Decimal


@dataclass(frozen=True)
class Facture:
    numero: str
    fournisseur_id: str
    commande_id: str
    date: date
    quantite: Decimal
    prix_unitaire: Decimal
    montant_ht: Decimal
    taux_tva: Decimal
    montant_ttc: Decimal
    iban: str


@dataclass(frozen=True)
class Motif:
    code: str
    gravite: str
    explication: str


@dataclass
class Resultat:
    facture: Facture
    motifs: list[Motif] = field(default_factory=list)

    @property
    def decision(self) -> str:
        gravites = {m.gravite for m in self.motifs}
        if BLOQUER in gravites:
            return BLOQUER
        return VERIFIER if VERIFIER in gravites else PAYER


def normaliser_numero(numero: str) -> str:
    """« FA-2026/001 » et « fa 2026 001 » désignent la même facture."""
    return re.sub(r"[^A-Z0-9]", "", numero.upper())


def controler(
    factures: list[Facture],
    commandes: list[Commande],
    receptions: list[Reception],
    fournisseurs: list[Fournisseur],
) -> list[Resultat]:
    """Applique toutes les règles, dans l'ordre d'arrivée des factures."""
    ref_fournisseurs = {f.id: f for f in fournisseurs}
    ref_commandes = {c.id: c for c in commandes}
    receptions_par_commande = defaultdict(list)
    for r in receptions:
        receptions_par_commande[r.commande_id].append(r)

    deja_vues: set[tuple[str, str]] = set()
    deja_facture: dict[str, Decimal] = defaultdict(Decimal)
    resultats = []

    for f in factures:
        res = Resultat(f)

        def signaler(code: str, gravite: str, explication: str, res: Resultat = res) -> None:
            res.motifs.append(Motif(code, gravite, explication))

        cle = (f.fournisseur_id, normaliser_numero(f.numero))
        if cle in deja_vues:
            signaler("DOUBLON", BLOQUER, f"La facture {f.numero} a déjà été reçue.")
        deja_vues.add(cle)

        fournisseur = ref_fournisseurs.get(f.fournisseur_id)
        if fournisseur is None:
            signaler("FOURNISSEUR_INCONNU", BLOQUER, f"{f.fournisseur_id} est absent du référentiel.")
        elif fournisseur.iban != f.iban:
            signaler("IBAN_MODIFIE", BLOQUER, "L'IBAN diffère du référentiel : risque de fraude.")

        if abs(f.quantite * f.prix_unitaire - f.montant_ht) > TOLERANCE_ARRONDI:
            signaler("CALCUL_HT", BLOQUER, "Quantité x prix unitaire ne donne pas le montant HT.")
        if abs(f.montant_ht * (1 + f.taux_tva) - f.montant_ttc) > TOLERANCE_ARRONDI:
            signaler("CALCUL_TVA", BLOQUER, "Montant HT + TVA ne donne pas le montant TTC.")

        commande = ref_commandes.get(f.commande_id)
        if commande is None:
            signaler("COMMANDE_ABSENTE", BLOQUER, f"Commande {f.commande_id or '(vide)'} introuvable.")
        elif commande.fournisseur_id != f.fournisseur_id:
            signaler("COMMANDE_AUTRE_FOURNISSEUR", BLOQUER, "La commande vise un autre fournisseur.")
        else:
            ecart = f.prix_unitaire / commande.prix_unitaire - 1
            if ecart > TOLERANCE_PRIX:
                signaler("PRIX_SUPERIEUR", BLOQUER, f"Prix facturé supérieur de {ecart:.1%} à la commande.")
            elif ecart < -TOLERANCE_PRIX:
                signaler("PRIX_INFERIEUR", VERIFIER, f"Prix facturé inférieur de {-ecart:.1%} à la commande.")

            recu = sum(
                (r.quantite for r in receptions_par_commande[commande.id] if r.date <= f.date),
                Decimal(0),
            )
            cumul = deja_facture[commande.id] + f.quantite
            if cumul > recu:
                signaler("QUANTITE_NON_RECUE", BLOQUER, f"{cumul} unités facturées pour {recu} reçues.")

        # Seules les factures non bloquées consomment la quantité reçue.
        if res.decision != BLOQUER:
            deja_facture[f.commande_id] += f.quantite
        resultats.append(res)
    return resultats
