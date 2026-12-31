# 14. Conseiller en boutique : ne promettre que ce qui existe

**Département :** relation client, vente · **Contexte :** une maison de luxe et ses six boutiques

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Un client écrit : « Un sac noir, je suis à Paris jusqu'à demain soir. Pas de toile, 2 500 € maximum. » Il faut croiser le catalogue, les stocks de chaque boutique et les délais de transfert. Une promesse fausse coûte plus cher qu'un « nous n'avons pas cela » : le client se déplace pour rien.

## La solution

Quatre façons de répondre sont comparées sur les mêmes demandes ([`conseillers.py`](conseillers.py)) :

- **Mots-clés**, sans IA.
- **Tout donner** au modèle : catalogue, stocks, délais, et il répond.
- **Agent** : le modèle appelle des outils, chercher une catégorie puis lire les dates de retrait.
- **Fiche + code** : le modèle tient à jour une fiche d'exigences, message après message, et [le code](boutique.py) cherche. Si rien ne convient, le code propose à quoi renoncer.

## Résultats

20 demandes de test, dont 6 sans solution et 7 en plusieurs messages. Trois passages par modèle :

| Méthode | DeepSeek, justes | Promesses fausses | Mistral, justes | Promesses fausses |
|---|---|---|---|---|
| Mots-clés, sans IA | 9 / 20 | 7 | 9 / 20 | 7 |
| Tout donner | 16 à 18 | 2 à 4 | 12 à 13 | 7 à 8 |
| Agent | **19** | **0** | 10 à 11 | 5 à 7 |
| Fiche + code | 16 à 17 | 2 à 3 | **17** | **3** |

| Par client, environ | DeepSeek | Mistral |
|---|---|---|
| Agent | 4 300 tokens, 15 s | 1 700 tokens, 2 s |
| Fiche + code | 1 600 tokens, 7 s | 1 000 tokens, 1,4 s |

**Ce que j'en retiens :**

- **La bonne architecture dépend du modèle.** Avec un modèle fort, l'agent gagne, en coûtant presque trois fois plus de tokens. Avec un petit modèle, l'agent fait à peine mieux que des mots-clés, et la fiche contrôlée par le code le fait passer de 10 à 17.
- **Une fiche ne comprend que ses propres cases.** « Des escarpins » devient « chaussures », et le code propose une espadrille. L'agent, lui, a lu le nom du produit.
- **L'oubli d'une case peut être absurde.** Pour « quelque chose de chaud à mettre autour du cou », la catégorie reste vide, et la fiche propose… des espadrilles. La prochaine correction est claire : sans catégorie, poser une question au client au lieu de proposer.

## Lancer

```bash
uv run python -m p14_conseiller_boutique
uv run python -m p14_conseiller_boutique demander "Je veux un foulard en soie rouge." "À Lyon, d'ici vendredi."
```

## Limites

- **Un petit catalogue : 24 produits.** Tout donner au modèle devient impossible avec des milliers de références, alors que les deux autres méthodes gardent leur principe.
- **J'ai corrigé une réponse attendue après un premier passage** : mon corrigé acceptait une espadrille pour « des escarpins ». Les méthodes n'ont pas été modifiées ensuite, et les trois passages ont été refaits.
- La fiche a été réglée sur cinq demandes de mise au point, plus longuement que les deux autres méthodes.
- Deux réponses illisibles de suite comptent comme un échec. C'est arrivé à DeepSeek dans deux passages sur trois, sur la même demande.
- Pas de réservation : entre la réponse et la visite, le produit peut être vendu.
