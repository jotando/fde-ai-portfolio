# 2. Machine learning : choisir les e-commerçants à appeler en premier

**Département :** prospection · **Contexte :** un spécialiste du paiement fractionné qui démarche des sites marchands

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

L'équipe commerciale peut appeler 150 prospects sur 1 500. Lesquels ? Trier par chiffre d'affaires est le réflexe habituel.

## Pourquoi du machine learning

Personne ne sait écrire la règle, mais l'historique des signatures existe. L'intérêt pour l'offre dépend de facteurs croisés : panier moyen, concurrent déjà en place, plateforme technique.

Le score porte sur des **entreprises**, pas sur des consommateurs. Ce n'est pas un score de crédit.

## La solution

- Séparation dans le temps : apprentissage sur le passé, évaluation sur la suite.
- Mesure métier : le nombre de signatures obtenues avec 150 appels.
- Comparaison avec ce que l'équipe ferait sans modèle.
- Huit jeux de données, parce qu'un seul tirage peut tromper.

## Résultats

Moyenne sur 8 tirages de données synthétiques :

| Méthode | AUC | Signatures pour 150 appels (min-max) |
|---|---|---|
| Appels au hasard | 0,500 | 16 |
| Tri par chiffre d'affaires | 0,503 | 16 (13-23) |
| Tri par visites du site | 0,584 | 29 (26-32) |
| Régression logistique | 0,782 | 55 (50-63) |
| Gradient boosting | 0,822 | **61** (50-71) |

**Ce que j'en retiens :** l'essentiel du gain vient du passage au modèle (29 → 55). Le boosting ajoute environ 6 signatures en moyenne, mais il fait jeu égal ou presque sur 2 tirages sur 8. Un premier essai, sur un seul tirage, donnait 50 aux deux modèles et aurait fait conclure que le boosting ne servait à rien.

**Démarche complète, avec graphiques :** [notebook pas à pas](../notebooks/02_ml_prospects.ipynb).

## Lancer

```bash
uv run python -m p02_ml_prospects
```

La liste d'appels est écrite dans `sorties/p02_prospects_a_appeler.csv`.

## Limites

- Les données sont simulées : les niveaux de performance ne se transposent pas. La méthode, si.
- En réel, seuls les prospects déjà appelés ont un résultat connu. Il faut garder une part d'appels au hasard, pour continuer d'apprendre et mesurer le vrai gain.
