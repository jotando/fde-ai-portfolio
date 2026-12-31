# 1. Règles écrites : contrôler les factures fournisseurs avant paiement

**Département :** comptabilité · **Contexte :** un grand énergéticien qui reçoit un flux continu de factures

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Avant de payer, un comptable compare la facture, la commande et la réception. Fait à la main, ce contrôle est lent, et un doublon ou un changement d'IBAN frauduleux peut passer.

## Pourquoi des règles, et pas un modèle

Le critère est connu, écrit et opposable. Un modèle statistique ajouterait de l'incertitude à une question qui n'en a pas, et il faudrait l'expliquer à un auditeur. Ici, chaque blocage donne son motif en clair.

## La solution

[`controle.py`](controle.py) applique dix contrôles : doublon, fournisseur inconnu, IBAN modifié, deux vérifications de calcul, commande absente ou d'un autre fournisseur, prix trop haut ou trop bas, quantité non reçue. Les montants sont en `Decimal`, jamais en `float`.

Trois détails comptent en pratique :

- `FA-2026-001` et `fa 2026 001` sont reconnus comme la même facture ;
- les facturations partielles sont cumulées et comparées aux quantités reçues ;
- une facture bloquée ne consomme pas la quantité reçue, sinon une fraude ferait bloquer la vraie facture.

## Résultats

Sur 300 factures fictives, dont 64 anomalies injectées :

| Mesure | Résultat |
|---|---|
| Factures payables sans intervention | 236 (79 %) |
| Anomalies retrouvées | 64 sur 64 |
| Fausses alertes | 0 sur 236 |

Ce score parfait est attendu : les anomalies ont été créées à partir des mêmes définitions que les règles. Il prouve que le code est correct, pas qu'il attraperait toutes les fraudes réelles.

## Lancer

```bash
uv run python -m p01_regles_factures
```

## Limites

- Une commande ne porte qu'une ligne, et les avoirs ne sont pas gérés.
- Les tolérances (2 % sur le prix) sont à fixer avec la comptabilité, sur son historique.
- Les règles disent qu'il y a un écart, pas pourquoi. C'est le rôle du [projet 5](../p05_agent_litiges/).
