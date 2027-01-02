# 17. Matrice de conformité : tient-on vraiment chaque exigence ?

**Département :** offres. **Contexte :** surveillance de sites, dossiers fictifs.

> Pour comprendre les schémas et les choix : [EXPLICATION.md](EXPLICATION.md). Pour décider d'abord de répondre ou non : [projet 4](../p04_genai_appels_offres/). Pour le prix et le délai : [projet 18](../p18_devis_offre/).

## Le problème

Avant d'envoyer une offre, il faut vérifier que chaque exigence du client a une réponse. L'erreur la plus chère est d'écrire « conforme » alors que la réponse ne le prouve pas. Il faut aussi repérer les chapitres qui se contredisent : 36 mois de garantie dans l'un, 24 dans l'autre.

## La solution

1. Le modèle relève les exigences. Le code vérifie que chaque phrase existe dans le cahier des charges.
2. Pour chaque exigence, le modèle cherche les passages de la réponse, puis juge sur ces seuls passages.
3. Le modèle lit les nombres de chaque chapitre, et le code les compare.

Sans preuve, le statut n'est jamais « conforme ». Si le modèle répond de façon illisible, la ligne est « à relire ».

## Résultats

Lot de test : 6 dossiers, 72 exigences, sur des thèmes jamais vus pendant le réglage. Deux passages par ligne, séparés par « puis ».

| Modèle et méthode | Exigences trouvées | Statuts justes | Fausses conformités | Contradictions trouvées (sur 6) | Contradictions inventées | Tokens par dossier |
|---|---|---|---|---|---|---|
| DeepSeek, tout en une demande | 60 puis 72 | 58 puis 69 | 0 puis 0 | 5 puis 5 | 0 puis 4 | 6 371 puis 6 782 |
| DeepSeek, méthode découpée | 72 puis 72 | 67 puis 66 | 0 puis 0 | 6 puis 6 | 0 puis 0 | 16 947 puis 17 076 |
| Mistral Small, tout en une demande | 68 puis 68 | 58 puis 56 | 2 puis 4 | 6 puis 6 | 18 puis 17 | 1 311 puis 1 313 |
| Mistral Small, méthode découpée | 70 puis 70 | 61 puis 59 | 0 puis 0 | 6 puis 6 | 0 puis 0 | 9 612 puis 9 406 |

Les fausses conformités se comptent sur les 54 exigences non tenues ou tenues en partie. Une recherche par mots-clés, sans IA, ne trouve que 25 exigences sur 72.

**Un incident pendant le test.** Aux deux premiers passages de la méthode découpée, Mistral a bouclé et le programme s'est arrêté. J'ai ajouté le statut « à relire », sans toucher aux consignes, puis j'ai relancé. Les lignes Mistral du tableau viennent des passages relancés. Dans le second, deux lignes sont « à relire ».

## Ce que j'en retiens

- **Découper rend le résultat plus stable, pas toujours plus juste.** Quand DeepSeek réussit en une demande, il a 69 statuts justes, mieux que les 67 de ma méthode. Mais l'autre fois, il perd un dossier entier.
- **Comparer des nombres est un travail de code.** Les contradictions inventées disparaissent avec les deux modèles.
- **La stabilité a un prix :** environ 2,5 fois plus de tokens avec DeepSeek, 7 fois plus avec Mistral.
- **Ma correction se discute.** J'avais noté « deux fausses alarmes par semaine » conforme à « une par jour au plus ». Les modèles répondent que les deux peuvent tomber le même jour. Ils ont raison, et je n'ai pas changé les scores.

## Lancer

```bash
uv run python -m p17_matrice_conformite exemple
uv run python -m p17_matrice_conformite test
```

Il faut un modèle, local ou hébergé. Le test prend de 3 à 10 minutes selon le modèle.

## Limites

- Les dossiers sont courts et fictifs. Un vrai cahier des charges fait des centaines de pages, avec des tableaux.
- J'ai écrit les exigences, les réponses et la correction. Un autre expert donnerait parfois un autre statut.
- Seuls quatre nombres sont comparés : délai, garantie, sites et jours de formation.
- Un dossier sur trois contient une phrase piégée (« tout est conforme »). La méthode découpée n'a donné aucune fausse conformité, mais six dossiers ne prouvent pas une protection.
- Un humain relit la matrice et s'engage. Le programme prépare son travail.
