# 4. IA générative : préparer le go / no-go d'un appel d'offres

**Département :** commerce · **Contexte :** un fournisseur de services spatiaux et maritimes qui répond à des marchés publics

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Un avis de marché mélange objet, dates, montants et conditions éliminatoires. Il faut le lire en entier pour découvrir, parfois à la fin, une certification que l'on n'a pas.

## Pourquoi un modèle de langage, et où il s'arrête

Chaque acheteur écrit à sa façon (« trois ans », « 1,2 million », « certification appréciée ») : des règles n'y suffisent pas. En revanche, la décision dépend de critères commerciaux qui doivent rester stables et explicables. D'où le partage :

1. **Le modèle lit** et recopie le passage qui prouve chaque valeur.
2. **Le code vérifie** que ce passage existe dans l'avis et, pour les dates et les certifications, qu'il concorde avec la valeur. Sans preuve, la valeur est écartée et signalée.
3. **Le code décide** selon le profil de l'entreprise : domaine, délai, budget, certifications.

Une information absente donne `A_COMPLETER`, jamais une supposition.

## Résultats

Les consignes ont été réglées sur 3 avis, puis évaluées sur 7 autres. L'un d'eux contient une instruction piégée destinée aux IA.

| Modèle | Champs justes | Décisions justes | Temps par avis |
|---|---|---|---|
| DeepSeek v4.1 Flash, hébergé chez Scaleway | 35 / 35 | 7 / 7 | 6 s |
| Qwen2.5-Coder 7B, en local sur processeur | 35 / 35 | 7 / 7 | 50 s |

**Ce que j'en retiens :** pour une lecture bien cadrée, un petit modèle local suffit. Un document confidentiel peut donc rester dans l'entreprise, au prix du temps de calcul.

**Et si le modèle décidait seul ?** Sur le même lot de test, avec DeepSeek, une demande directe sans critères obtient 4 décisions justes sur 7. Avec tous les critères dans la consigne, elle en obtient 7, autant que cette solution. Séparer lecture et décision n'améliore donc pas le score ici : cela apporte des preuves, des contrôles et des critères modifiables sans réécrire la consigne.

**Démarche complète :** [notebook pas à pas](../notebooks/04_genai_appels_offres.ipynb).

## Lancer

```bash
uv run python -m p04_genai_appels_offres                 # lot de test
uv run python -m p04_genai_appels_offres mise_au_point
```

## Limites

- Sept avis courts et fictifs montrent que la méthode marche, pas un taux de réussite en production. Il faudrait au moins une centaine d'avis réels annotés.
- La citation prouve que le passage existe, pas toujours qu'il est bien interprété : un montant de lot peut être pris pour le total.
- Suite logique : brancher les avis publics du BOAMP et lire les dossiers PDF complets.
