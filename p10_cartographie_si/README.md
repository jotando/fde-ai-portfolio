# 10. Cartographie du SI : une carte qui reste vraie

**Département :** architecture d'entreprise, DSI · **Contexte :** l'exploitant d'un réseau de transport urbain

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

L'architecte tient la carte des applications et de leurs échanges. Elle sert à répondre à « que se passe-t-il si on arrête cet outil ? ». Mais les projets changent les échanges sans prévenir, et la carte devient fausse. Personne ne relit tous les comptes rendus pour la corriger.

## La solution

- **La carte est un fichier texte** ([`carte.toml`](donnees/carte.toml)) : 16 applications, 18 échanges, un responsable et une date de relecture par fiche.
- **Le code la contrôle** ([`carte.py`](carte.py)) : complétude, fraîcheur, écarts aux principes d'urbanisation, analyse d'impact avec le chemin.
- **Un modèle lit les comptes rendus** ([`lecture.py`](lecture.py)) et propose des mises à jour, avec la phrase qui les prouve. Le code rejette ce qui contredit la carte. **Le responsable valide.**

## Résultats

La carte de départ : 94 % de fiches avec un responsable, 81 % relues depuis moins d'un an, et seulement 44 % des échanges qui passent par le socle commun. Douze écarts sont expliqués un par un.

Lecture de 14 comptes rendus de test, qui contiennent 10 changements réels et des pièges : projet refusé, annulé, à l'étude, instruction cachée. Trois passages par modèle :

| Méthode | Changements trouvés | Fausses propositions | Documents sans erreur |
|---|---|---|---|
| Mots-clés, sans IA | 1 / 10 | 0 | 7 / 14 |
| Mistral Small 24B | 7 à 10 / 10 | 4 à 8 | 11 / 14 |
| **DeepSeek V4.1 Flash** | **10 / 10** | **0** | **14 / 14** |

**Ce que j'en retiens :** le choix du modèle compte beaucoup ici. Mistral comprend le changement, mais ajoute souvent une suppression en trop. Il a aussi obéi à une instruction cachée dans un compte rendu. La phrase citée existait bien : **vérifier une citation prouve que le texte est là, pas qu'il faut le croire.** La validation humaine n'est donc pas une formalité.

Le contrôle par le code écarte une erreur par passage, un échange vers un portail absent de la carte. C'est aussi une information : il manque peut-être une fiche.

## Lancer

```bash
uv run python -m p10_cartographie_si                  # indicateurs et écarts, sans modèle
uv run python -m p10_cartographie_si impact PLANIF    # qui est touché si cet outil s'arrête ?
uv run python -m p10_cartographie_si vue              # schéma Mermaid
uv run python -m p10_cartographie_si lire             # lecture des comptes rendus, avec un modèle
```

## Limites

- Les comptes rendus sont courts, fictifs et écrits par la même personne que la solution. De vrais documents sont plus longs et plus flous.
- La méthode par mots-clés est simple. Une version travaillée ferait mieux.
- L'analyse d'impact suppose que tout ce qui est en aval est touché. En réalité, certains échanges peuvent s'arrêter un jour sans conséquence.
- Pas d'échange avec un outil d'architecture du marché, ni d'export au format ArchiMate.
