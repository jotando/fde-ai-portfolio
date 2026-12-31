# 16. Une plateforme de modèles pour plusieurs administrations

**Département :** DSI, infrastructure · **Contexte :** le secteur public, avec des modèles hébergés sur ses propres serveurs

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Cinq services partagent les mêmes serveurs de modèles. Tout va bien, jusqu'au jour où l'urbanisme lance 3 000 documents d'archives, ou qu'un programme des écoles se met à boucler. L'agent d'accueil attend alors six minutes devant un usager. Le réflexe est d'acheter des serveurs. Est-ce le bon ?

## La solution

Une simulation d'une heure de pointe ([`simulation.py`](simulation.py)) compare trois règles de passage, dans quatre situations. Les hypothèses sont [dans un fichier](plateforme.toml), à remplacer par des mesures.

- **File unique :** premier arrivé, premier servi.
- **Priorité :** les demandes des personnes passent avant le travail de fond, qui laisse un quart des places libres.
- **Partage :** pareil, et entre demandes de personnes, le service qui occupe le moins de places passe d'abord.

## Résultats

Objectif : 95 % des premiers mots en moins de 3 secondes. Mesuré avec 2 serveurs, sur les services qui ne causent **pas** l'incident, en 5 tirages :

| Situation | File unique | Priorité | Partage |
|---|---|---|---|
| Heure de pointe normale | 100 % | 100 % | 100 % |
| 3 000 documents d'un coup | 80 % | 99 % | **99 %** |
| Programme qui boucle, et se dit prioritaire | 59 % | 59 % | **100 %** |
| Un serveur en panne dix minutes | 100 % | 100 % | 100 % |

**Combien de serveurs faut-il ?**

| Situation | File unique | Priorité | Partage |
|---|---|---|---|
| Normale | 1 | 1 | 1 |
| 3 000 documents | plus de 6 | 1 | **1** |
| Programme qui boucle | 3 | 3 | **1** |
| Panne d'un serveur | 2 | 2 | **2** |

**Ce que j'en retiens :**

- **Une règle de passage vaut mieux que des serveurs.** Avec la file unique, six serveurs ne suffisent pas toujours face aux archives. Avec le partage, un seul suffit.
- **La priorité seule fait confiance à l'étiquette.** Un programme qui se dit prioritaire la contourne. Le partage tient, parce qu'il regarde la consommation.
- **Le second serveur sert à la panne, pas à la charge.** Une bonne règle ne remplace pas un serveur éteint.
- **Le prix à payer est clair :** les archives finissent en 13 minutes au lieu de 9.

## Lancer

```bash
uv run python -m p16_inference_partagee          # les incidents, environ 10 s
uv run python -m p16_inference_partagee parc     # le nombre de serveurs, 1 à 2 minutes
```

## Limites

- **Aucun vrai serveur n'a été mesuré.** Débits et volumes sont des hypothèses : les nombres de serveurs ne sont pas une recommandation d'achat. Un essai de charge sur le vrai matériel doit précéder toute décision.
- Le modèle de serveur est simplifié : pas de mémoire limitée pour les longs textes, pas de réutilisation des débuts de question communs.
- Cinq tirages, une seule heure, un incident à la fois.
- Le partage protège les autres services, pas le service fautif. Il faut aussi des quotas et une alerte.
