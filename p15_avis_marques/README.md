# 15. Avis clients : quelle marque faut-il revoir ?

**Département :** marketing, gestion de portefeuille · **Contexte :** un groupe de grande consommation et ses quatre marques de biscuits

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

La direction veut savoir quelle marque satisfait le moins ses clients, pour la reformuler ou l'arrêter. Elle a des milliers d'avis en ligne. Mais ceux qui écrivent ne sont pas ceux qui achètent, beaucoup d'avis visent le transporteur, et certains viennent d'une campagne.

## La solution

1. **Un modèle lit chaque avis** ([`lecture.py`](lecture.py)) : opinion positive ou négative, et sujet. Les plaintes de livraison sont écartées.
2. **Le code corrige** ([`arbitrage.py`](arbitrage.py)) : un avis par personne, puis chaque canal de vente pèse selon ses ventes réelles.
3. **Le code dit s'il sait.** Si l'écart entre les deux dernières marques peut venir du hasard, il répond « attendre ».

## Résultats

**Lire.** 54 avis de test, dont des ironiques (« Le chien a adoré. Nous, moins. ») :

| | Opinion juste | Produit ou transport |
|---|---|---|
| Mots-clés, sans IA | 28 / 54 | 53 / 54 |
| Mistral Small 24B | 53 / 54 | 54 / 54 |
| DeepSeek V4.1 Flash | **54 / 54** | 54 / 54 |

**Décider.** 1 000 marchés simulés, dont on connaît la vraie réponse, avec 400 avis par marque :

| Méthode | Bonne marque | Mauvaise marque | Attendre |
|---|---|---|---|
| Moyenne des étoiles | 55 % | 45 % | |
| Lecture par DeepSeek, sans correction | 55 % | 45 % | |
| Étoiles corrigées, sans IA | 71 % | 29 % | |
| Lecture par DeepSeek, corrigée | **78 %** | 22 % | |
| Lecture corrigée et prudente | 34 % | **1 %** | 65 % |

Avec davantage d'avis, la méthode corrigée continue de progresser. La moyenne des étoiles, elle, plafonne :

| Avis par marque | Étoiles | Lecture corrigée | Prudente : bonne / attendre |
|---|---|---|---|
| 400 | 55 % | 78 % | 34 % / 65 % |
| 1 600 | 61 % | 90 % | 60 % / 40 % |
| 6 400 | 61 % | 95 % | 79 % / 20 % |

**Ce que j'en retiens :**

- **Une lecture parfaite d'avis biaisés donne une réponse biaisée.** Seul, le modèle n'apporte rien de plus que les étoiles.
- **La statistique d'abord, l'IA ensuite.** Corriger les étoiles rapporte 16 points sans aucun modèle. Le modèle en ajoute 7, en écartant les plaintes de livraison.
- **Accumuler des avis ne répare pas un biais.** Seize fois plus d'avis ne font gagner que 6 points aux étoiles.
- **« Nous ne savons pas encore » est une réponse utile** avant d'arrêter une marque.

## Lancer

```bash
uv run python -m p15_avis_marques          # avec les lectures enregistrées, sans modèle
uv run python -m p15_avis_marques 1600     # davantage d'avis
uv run python -m p15_avis_marques lire     # relire les avis avec un modèle
```

## Limites

- **Les défauts simulés sont ceux que mes corrections visent.** En réel, il y en a d'autres : clients extrêmes surreprésentés, faux comptes plus discrets. Le gain y serait plus faible.
- 54 phrases écrites par moi, tirées de nombreuses fois. De vrais avis sont plus longs et mélangent les sujets.
- Les ventes par canal sont supposées connues et exactes.
- Être la moins appréciée ne suffit pas pour arrêter une marque : marge, volume et image comptent aussi.
