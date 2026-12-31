# 12. Suivre un modèle en production : quand faut-il le remplacer ?

**Département :** gestion des sinistres · **Contexte :** un assureur automobile

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Un modèle trie les déclarations de sinistre : dossier simple, ou dossier complexe qui demande un expert. Le jour de sa mise en service, il est bon. Puis les voitures électriques se répandent, un partenaire change l'unité d'un fichier, et personne ne s'en aperçoit. Le modèle ne plante pas : il se trompe en silence.

## La solution

Quatre façons d'exploiter le même modèle sont rejouées sur les mêmes dossiers, pendant deux ans simulés :

- **Règle métier**, sans IA : un blessé ou un gros montant.
- **Modèle figé** : entraîné une fois, jamais touché.
- **Réentraînement aveugle** : une nouvelle version chaque mois, livrée sans contrôle.
- **Suivi contrôlé** ([`suivi.py`](suivi.py)) : les données sont vérifiées à l'entrée, et un remplaçant n'est livré que s'il réduit le coût d'au moins 2 % sur un mois qu'il n'a pas vu.

## Résultats

Coût moyen par dossier en euros, sur 20 tirages jamais utilisés pour les réglages :

| Période | Règle métier | Figé | Aveugle | **Contrôlé** |
|---|---|---|---|---|
| Avant tout changement | 58,6 | 49,6 | 49,7 | 49,6 |
| Les véhicules électriques se répandent | 85,5 | 84,8 | **67,6** | 69,8 |
| Kilométrage reçu en mètres, deux mois | 145,6 | 109,7 | 75,8 | **69,2** |
| Après la panne | 144,6 | 161,3 | 61,1 | 61,3 |
| **Deux ans** | 101,2 | 100,6 | **63,2** | 63,8 |
| Versions déployées | | 1 | 25 | **9** |

**Ce que j'en retiens :**

- **Ne rien faire coûte cher.** Sur deux ans, le modèle figé ne fait pas mieux que la règle métier.
- **Le suivi contrôlé n'est pas moins cher que le réentraînement aveugle.** Il l'est dans 4 tirages sur 20 seulement. Sa prudence le ralentit quand le monde change.
- **Son intérêt est ailleurs :** presque le même coût avec 9 mises en production au lieu de 25, une panne signalée dès le premier mois dans les 20 tirages, et un journal qui explique chaque changement. Dans un métier contrôlé, cela pèse. Dans un autre, je choisirais peut-être le plus simple.

## Lancer

```bash
uv run python -m p12_suivi_modele          # une trentaine de secondes, aucun modèle de langage
```

## Limites

- Tout est simulé, y compris la dérive et la panne. Les écarts dépendent de ces hypothèses et des coûts retenus (150 € et 900 €).
- Mon contrôle de vraisemblance repère un facteur 3. Une panne plus discrète passerait.
- L'alerte de dérive arrive au mois 10, alors que le changement commence au mois 6 : le début est trop progressif pour ce seuil.
- Le retour en arrière n'est pas simulé, et l'équité entre assurés n'est pas étudiée. Elle devrait l'être avant un usage réel.
