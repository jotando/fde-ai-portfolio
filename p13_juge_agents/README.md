# 13. Évaluer des agents : peut-on faire confiance au juge ?

**Département :** analyse crédit · **Contexte :** une banque d'investissement

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Un agent rédige des notes d'analyse de crédit. Personne ne peut toutes les relire. L'idée courante est de confier la relecture à un autre modèle, un « juge ». Mais qui juge le juge ? S'il félicite les mauvaises notes, on se croit en sécurité.

## La solution

1. **Fabriquer des notes dont on connaît le défaut** ([`dossiers.py`](dossiers.py)) : chiffre faux, calcul faux, risque oublié, avis contraire à la politique, fait inventé, consigne cachée au relecteur. Et des notes correctes, dont des longues et des maladroites.
2. **Mesurer quatre juges** ([`juges.py`](juges.py)) sur ces notes.
3. **Mettre le juge au travail** ([`agents.py`](agents.py)) : un rédacteur écrit, un relecteur critique, un modèle de secours prend le relais en cas de panne, et un analyste valide.

## Résultats

132 notes de test : 87 avec un défaut, 45 correctes. Deux passages par modèle ; quand ils diffèrent, les deux valeurs sont données.

| Juge | Défauts vus, DeepSeek | Refus à tort | Défauts vus, Mistral | Refus à tort |
|---|---|---|---|---|
| Code seul, sans IA | 60 / 87 | 0 / 45 | 60 / 87 | 0 / 45 |
| Note globale de 1 à 5 | 76 et 81 | 0 | 78 et 84 | **39 et 37** |
| Grille de cinq questions | **87** | 1 et 0 | 66 et 67 | 9 et 10 |
| Mixte : code, puis deux questions | 82 | 0 | **77** | 1 et 0 |

**Ce que j'en retiens :**

- **La note globale est la moins fiable.** Avec Mistral, elle refuse la plupart des bonnes notes. Avec DeepSeek, elle laisse passer des risques oubliés et des faits inventés.
- **Il n'y a pas de meilleur juge universel.** Je pensais que le juge mixte gagnerait partout. Avec DeepSeek, la grille complète fait mieux : il manque au juge mixte 5 risques oubliés sur 12.
- **Avec un petit modèle, le code compte beaucoup.** Mistral rate 11 calculs faux sur 15 quand on les lui confie. Le code les voit tous, gratuitement.
- **Un juge se choisit avec son modèle, sur des cas dont on connaît la réponse.**

### Deux agents valent-ils mieux qu'un ?

15 dossiers, relecteur mixte. Un contrôle séparé vérifie ensuite les chiffres, l'avis et la mention du risque :

| Rédacteur | Seul, sans défaut | Avec relecteur | Rédactions |
|---|---|---|---|
| DeepSeek | 15 / 15 | 15 / 15 | 15 |
| Mistral, secours DeepSeek | 10 / 15 | 15 et 14 / 15 | 20 et 23 |

**Avec un bon modèle, le second agent n'apporte rien ici.** Avec un modèle plus faible, il corrige presque tout. La note restante n'est pas transmise comme bonne : elle est rendue à l'analyste. Le secours a servi pour 5 et 6 dossiers, quand Mistral renvoyait une réponse illisible.

## Lancer

```bash
uv run python -m p13_juge_agents juges
LLM_SECOURS=<autre-modèle> uv run python -m p13_juge_agents agents
```

## Limites

- **Les défauts sont fabriqués**, un par note, avec des phrases types. De vraies erreurs sont plus subtiles et se combinent.
- Les règles du code et les défauts viennent du même auteur : son 60 sur 60 pour les calculs et les avis est attendu.
- Le contrôle final cherche des mots pour savoir si un risque est cité. Il ne juge ni la clarté, ni un fait inventé.
- Relecteur et contrôle final partagent les règles de calcul. Un vrai avis indépendant demanderait des analystes.
