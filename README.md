# Dix-huit problèmes métier, des règles écrites à la flotte d'agents

[![tests](https://github.com/jotando/fde-ai-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/jotando/fde-ai-portfolio/actions)

Je suis Johann Otando, Forward Deployed AI Engineer à Toulouse. Mon métier est de partir d'un problème de terrain et de choisir la solution **la plus simple qui le résout**. Parfois c'est un agent, parfois ce sont dix règles bien écrites.

Ce portfolio le montre sur dix-huit cas courts, exécutables et mesurés.

**Pour commencer, trois projets ont leur propre dépôt :**

- **[Assistant documentaire sécurisé](https://github.com/jotando/assistant-documentaire-securise)** : du besoin au service sur Kubernetes, sans laisser fuir un document interdit (projets 8 et 9).
- **[Agent de code sous contrôle](https://github.com/jotando/agent-code-ci)** : des critères de décision écrits avant l'essai (projet 11).
- **[Conseiller en boutique](https://github.com/jotando/conseiller-boutique-ia)** : quatre architectures comparées sur les mêmes demandes (projet 14).

Les autres sont ici.

| | Famille d'IA | Problème | Département | Contexte |
|---|---|---|---|---|
| [1](p01_regles_factures/) | Règles écrites | Bloquer les factures fausses ou frauduleuses avant paiement | Comptabilité | Énergie |
| [2](p02_ml_prospects/) | Machine learning | Choisir les e-commerçants à appeler en premier | Prospection | Paiement |
| [3](p03_dl_trajectoires/) | Deep learning | Reconnaître le comportement d'un navire | Production | Spatial et maritime |
| [4](p04_genai_appels_offres/) | IA générative | Lire un appel d'offres et préparer le go / no-go | Commerce | Spatial et maritime |
| [5](p05_agent_litiges/) | IA agentique | Instruire les factures bloquées par le projet 1 | Comptabilité | Énergie |
| [6](p06_harness_agents/) | Harness d'agents | Fiabiliser et gouverner une flotte d'agents | DSI | Banque du commerce |
| [7](p07_passerelle_frugale/) | Passerelle IA | Envoyer chaque demande au bon modèle, sans laisser sortir les données sensibles | Production | Aéronautique |
| [8](https://github.com/jotando/assistant-documentaire-securise/tree/main/assistant_documentaire) | RAG sécurisé | Répondre à partir des notices, sans révéler un document interdit | Maintenance | Électronique de défense |
| [9](https://github.com/jotando/assistant-documentaire-securise/tree/main/service_assistant) | Mise en service | Transformer l'assistant du projet 8 en service qui supporte les pannes et les mises à jour | DSI | Électronique de défense |
| [10](p10_cartographie_si/) | Architecture d'entreprise | Tenir à jour la carte du système d'information et mesurer l'impact d'un changement | Architecture, DSI | Transport public |
| [11](https://github.com/jotando/agent-code-ci) | Agent de code | Décider, avec des critères écrits d'avance, si un agent peut corriger nos tickets | Développement | Édition de logiciels |
| [12](p12_suivi_modele/) | MLOps | Savoir quand remplacer un modèle en production | Sinistres | Assurance |
| [13](p13_juge_agents/) | Évaluation d'agents | Vérifier le juge automatique avant de lui confier le travail d'autres agents | Analyse crédit | Banque d'investissement |
| [14](https://github.com/jotando/conseiller-boutique-ia) | Agent avec outils | Conseiller un client selon le catalogue, les stocks et les boutiques | Relation client | Luxe |
| [15](p15_avis_marques/) | Lecture d'avis et statistique | Décider quelle marque revoir, malgré des avis biaisés | Marketing | Grande consommation |
| [16](p16_inference_partagee/) | Plateforme de modèles | Partager des serveurs de modèles entre services sans que l'un bloque les autres | DSI | Secteur public |
| [17](p17_matrice_conformite/) | IA générative contrôlée | Vérifier qu'une réponse à appel d'offres tient chaque exigence, sans se contredire | Offres | Surveillance de sites |
| [18](p18_devis_offre/) | Simulation et planification | Annoncer un coût et un délai que l'on pourra tenir | Offres, ingénierie | Surveillance de sites |

Les projets 8, 9, 11 et 14 se lancent depuis leur propre dépôt. Chaque projet contient une page `EXPLICATION.md`, qui part du besoin, décrit la solution avec des schémas, puis argumente les choix techniques.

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
- **Une consigne n'est pas une barrière.** Dans le projet 8, demander au modèle de taire les documents interdits laisse passer 36 fuites sur 132 questions avec Mistral Small, et 9 avec DeepSeek. Filtrer avant la recherche les ramène à zéro.
- **Un outil plus riche doit prouver son gain.** Toujours dans le projet 8, une base de connaissances rédigée par IA (OpenKB) répond aussi juste que le RAG simple, pour environ 18 fois le prix par question.
- **Un prototype juste n'est pas encore un service.** Dans le projet 9, livrer une version défectueuse coupe tout avec un déploiement minimal. Avec deux exemplaires et des contrôles de santé, aucune des 862 questions posées pendant l'incident ne reste sans réponse.
- **Une protection non essayée n'en est pas une.** Toujours dans le projet 9, des règles réseau acceptées sans erreur ne bloquaient rien sur mon poste.
- **Une citation exacte ne suffit pas à croire un texte.** Dans le projet 10, un modèle a obéi à une instruction cachée dans un compte rendu, citation correcte à l'appui.
- **De bons contrôles aident aussi l'agent.** Dans le projet 11, les refus expliqués du pipeline font passer un petit modèle de 5 à 7 tickets justes, sans aucun mauvais correctif à la relecture.
- **La prudence a un prix.** Dans le projet 12, contrôler chaque remplacement de modèle ne réduit pas le coût par rapport à un réentraînement aveugle. Cela divise les mises en production par près de trois et signale une panne de fichier dès le premier mois.
- **Un juge automatique se teste avant de servir.** Dans le projet 13, demander une note sur 5 à Mistral fait refuser au moins 37 bonnes notes sur 45. Des questions précises et des calculs faits par le code corrigent presque tout.
- **La bonne architecture dépend du modèle.** Dans le projet 14, l'agent avec outils réussit 19 demandes sur 20 avec DeepSeek, mais 10 ou 11 avec Mistral. Pour ce dernier, une fiche remplie par le modèle et vérifiée par le code monte à 17.
- **Bien lire des données biaisées ne suffit pas.** Dans le projet 15, une lecture parfaite des avis ne décide pas mieux que la moyenne des étoiles. Avec une correction statistique, on passe de 55 % à 78 % de bonnes décisions.
- **Une règle de partage peut valoir plus que des serveurs.** Dans le projet 16, une simulation, six serveurs ne suffisent pas toujours avec une file unique, là où un seul suffit avec des priorités.
- **Demander à un modèle de tout vérifier d'un coup est risqué.** Dans le projet 17, Mistral invente alors 17 ou 18 contradictions dans six dossiers. En découpant la question et en laissant le code comparer les nombres : aucune.
- **Une simulation ne vaut que par son passé.** Dans le projet 18, celle qui croit les estimations tient 56 % des prix au lieu des 80 % promis. Un barème de trois coefficients tirés des projets terminés fait presque aussi bien qu'une simulation bien réglée.

Ces chiffres viennent de petits jeux synthétiques. Ils comparent des méthodes et ne prédisent pas une performance en production.

## Principes communs

- **Une référence sans IA à chaque fois.** Un modèle doit prouver qu'il fait mieux que la méthode actuelle.
- **Le modèle lit, le code décide.** Les seuils et les garde-fous sont dans le code, testés, et non dans une consigne.
- **Un humain valide** toute action qui a un effet.
- **Souveraineté par configuration.** Les projets à base de modèles de langage tournent en local avec Ollama, ou sur toute API compatible OpenAI, par exemple Scaleway.

## Lancer

Il faut [uv](https://docs.astral.sh/uv/). Les projets 4, 5, 6, 10, 13 et 17 demandent en plus [Ollama](https://ollama.com/) ou une clé d'API, sauf pour les commandes du premier groupe.

```bash
uv sync
uv run pytest                          # aucun modèle de langage requis
uv run python -m p01_regles_factures
uv run python -m p02_ml_prospects
uv run python -m p03_dl_trajectoires
uv run python -m p06_harness_agents panne
uv run python -m p07_passerelle_frugale
uv run python -m p10_cartographie_si
uv run python -m p12_suivi_modele
uv run python -m p15_avis_marques
uv run python -m p16_inference_partagee
uv run python -m p18_devis_offre

ollama pull qwen2.5-coder
uv run python -m p04_genai_appels_offres
uv run python -m p05_agent_litiges
uv run python -m p06_harness_agents comparer
uv run python -m p10_cartographie_si lire
uv run python -m p13_juge_agents
uv run python -m p17_matrice_conformite
```

Pour un autre fournisseur, copier `.env.example` en `.env`, puis comparer ses modèles avec `uv run python -m commun.comparer`.

### Dans VS Code

1. Installer les extensions Python et Jupyter, puis ouvrir le dossier du dépôt.
2. Dans le terminal : `uv sync --group notebooks`
3. Ouvrir un notebook, cliquer sur **Select Kernel** (Sélectionner le noyau), puis choisir l'environnement Python `.venv` du projet.
4. Cliquer sur **Run All** (Exécuter tout). Les notebooks 2 et 3 n'ont besoin ni de clé d'API, ni de GPU.

## Transparence

Les scénarios sont fictifs et toutes les données sont synthétiques. Les domaines servent à situer le contexte : aucune entreprise n'a commandé, fourni ou validé quoi que ce soit ici. Le code a été écrit avec l'aide de Claude Code.
