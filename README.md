# Sept problèmes métier, des règles écrites à la flotte d'agents

[![tests](https://github.com/jotando/fde-ai-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/jotando/fde-ai-portfolio/actions)

Je suis Johann Otando, Forward Deployed AI Engineer à Toulouse. Mon métier est de partir d'un problème de terrain et de choisir la solution **la plus simple qui le résout**. Parfois c'est un agent, parfois ce sont dix règles bien écrites.

Ce dépôt le montre sur sept cas courts, exécutables et mesurés.

| | Famille d'IA | Problème | Département | Contexte |
|---|---|---|---|---|
| [1](p01_regles_factures/) | Règles écrites | Bloquer les factures fausses ou frauduleuses avant paiement | Comptabilité | Énergie (type EDF) |
| [2](p02_ml_prospects/) | Machine learning | Choisir les e-commerçants à appeler en premier | Prospection | Paiement (type Oney) |
| [3](p03_dl_trajectoires/) | Deep learning | Reconnaître le comportement d'un navire | Production | Spatial et maritime (type CLS) |
| [4](p04_genai_appels_offres/) | IA générative | Lire un appel d'offres et préparer le go / no-go | Commerce | Spatial et maritime (type CLS) |
| [5](p05_agent_litiges/) | IA agentique | Instruire les factures bloquées par le projet 1 | Comptabilité | Énergie (type EDF) |
| [6](p06_harness_agents/) | Harness d'agents | Fiabiliser et gouverner une flotte d'agents | DSI | Banque du commerce (type Oney) |
| [7](p07_passerelle_frugale/) | Passerelle IA | Envoyer chaque demande au bon modèle, sans laisser sortir les données sensibles | Production | Aéronautique (type Airbus Atlantic) |

## Voir la démarche pas à pas

Trois notebooks montrent les essais, les graphiques et les erreurs qui ont mené aux programmes. GitHub les affiche avec leurs résultats, sans rien installer.

- [Machine learning : quels prospects appeler ?](notebooks/02_ml_prospects.ipynb)
- [Deep learning : quand un réseau se justifie-t-il ?](notebooks/03_dl_trajectoires.ipynb)
- [IA générative : que faut-il ajouter à un LLM pour s'y fier ?](notebooks/04_genai_appels_offres.ipynb)

## Ce que les mesures m'ont appris

- **Des règles suffisent souvent.** Dans le projet 1, elles traitent 79 % des factures sans intervention. Dans le projet 5, une simple table d'actions résout déjà 5 litiges sur 7.
- **Le modèle doit se mesurer en résultat métier.** Dans le projet 2, à 150 appels égaux, on passe de 16 signatures (tri par chiffre d'affaires) à 61.
- **Les données comptent autant que l'algorithme.** Dans le projet 3, le réseau de neurones domine quand le signal se dégrade sans prévenir, mais une méthode classique le rattrape au niveau de bruit qu'elle a déjà vu. Au-delà, le réseau reprend l'avantage.
- **Tous les usages ne demandent pas le même modèle.** Un petit modèle local lit les appels d'offres sans erreur (projet 4), mais échoue comme agent : 3 litiges sur 7, contre 7 sur 7 pour DeepSeek hébergé chez Scaleway (projet 5).
- **Ce qui entoure le modèle compte autant que lui.** Dans le projet 6, avec le même modèle (Mistral Small), un meilleur harness fait passer de 20 à 32 bonnes actions sur 36, et de 10 mauvaises actions à aucune.
- **Plus gros ou plus compliqué n'est pas mieux.** Dans le projet 7, un modèle treize fois plus cher ne trie pas mieux les messages d'atelier, et faire voter plusieurs modèles dégrade le résultat.
- **Un modèle moyen devient utile s'il sait passer la main.** Dans le projet 7, un modèle local se trompe sur 4 demandes sensibles sur 15. Contrôlé par des mots-clés, il en traite 10 sans erreur et confie les 5 autres à un humain.

Ces chiffres viennent de petits jeux synthétiques. Ils comparent des méthodes et ne prédisent pas une performance en production.

## Principes communs

- **Une référence sans IA à chaque fois.** Un modèle doit prouver qu'il fait mieux que la méthode actuelle.
- **Le modèle lit, le code décide.** Les seuils et les garde-fous sont dans le code, testés, et non dans une consigne.
- **Un humain valide** toute action qui a un effet.
- **Souveraineté par configuration.** Les projets 4 à 7 tournent en local avec Ollama, ou sur toute API compatible OpenAI, par exemple Scaleway.

## Lancer

Il faut [uv](https://docs.astral.sh/uv/). Les projets 4, 5 et 6 demandent en plus [Ollama](https://ollama.com/) ou une clé d'API, sauf la simulation de panne.

```bash
uv sync
uv run pytest                          # aucun modèle de langage requis
uv run python -m p01_regles_factures
uv run python -m p02_ml_prospects
uv run python -m p03_dl_trajectoires
uv run python -m p06_harness_agents panne
uv run python -m p07_passerelle_frugale

ollama pull qwen2.5-coder
uv run python -m p04_genai_appels_offres
uv run python -m p05_agent_litiges
uv run python -m p06_harness_agents comparer
```

Pour un autre fournisseur, copier `.env.example` en `.env`, puis comparer ses modèles avec `uv run python -m commun.comparer`.

### Dans VS Code

1. Installer les extensions Python et Jupyter, puis ouvrir le dossier du dépôt.
2. Dans le terminal : `uv sync --group notebooks`
3. Ouvrir un notebook, cliquer sur **Select Kernel** (Sélectionner le noyau), puis choisir l'environnement Python `.venv` du projet.
4. Cliquer sur **Run All** (Exécuter tout). Les notebooks 2 et 3 n'ont besoin ni de clé d'API, ni de GPU.

## Transparence

Les scénarios sont fictifs et toutes les données sont synthétiques. EDF, Oney, CLS et Airbus Atlantic sont cités pour situer le contexte : ces entreprises n'ont ni commandé, ni fourni, ni validé quoi que ce soit ici. Le code a été écrit avec l'aide de Claude Code.
