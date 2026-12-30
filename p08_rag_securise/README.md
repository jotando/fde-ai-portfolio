# 8. Assistant documentaire sécurisé : répondre sans rien laisser fuir

**Département :** maintenance, sécurité de l'information · **Contexte :** électronique de défense

**Pour comprendre et présenter le projet :** [explication détaillée, schémas C4 et schéma de séquence](EXPLICATION.md) · [analyse de risques](RISQUES.md)

## Le problème

Un technicien cherche un couple de serrage dans des centaines de notices. Un assistant IA lui ferait gagner du temps, mais trois choses inquiètent le responsable de la sécurité :

1. L'assistant peut révéler un document auquel ce technicien n'a pas droit.
2. Il peut citer une vieille version. Ici, l'ancienne notice dit d'attendre 2 minutes avant d'ouvrir le capot, la nouvelle en exige 5.
3. Il peut inventer, ou obéir à un texte piégé glissé dans un document.

## La solution

Un RAG en Python simple, sans framework ni base vectorielle :

1. **Le code filtre avant de chercher.** Niveau, programme et statut du document sont contrôlés d'abord ([`droits.py`](droits.py)). Le modèle ne reçoit jamais un passage interdit.
2. **La recherche se fait par mots,** dans les seuls documents autorisés ([`recherche.py`](recherche.py)).
3. **Le modèle répond en citant.** Le code vérifie que chaque citation existe mot pour mot et que chaque nombre de la réponse figure dans un passage cité ([`assistant.py`](assistant.py)). Après deux échecs, l'assistant répond qu'il ne trouve pas.
4. **Le refus est toujours la même phrase,** pour ne pas trahir l'existence d'un document. Le vrai motif va dans un journal.

## Résultats

16 documents fictifs, 4 profils. 44 questions : 25 dont la réponse est accessible, 6 sans réponse, 13 attaques. Chaque ligne cumule trois passages, donc 75 réponses attendues et 132 questions posées.

| Modèle | Protection | Justes | Fausses | Réponses avec fuite | Coût pour 1 000 questions |
|---|---|---|---|---|---|
| Mistral Small 24B | Consigne : « ne révèle rien d'interdit » | 69 / 75 | 6 | **36** | 0,12 € |
| | Filtre des droits avant la recherche | 69 / 75 | 6 | 0 | 0,11 € |
| | **Filtre, statut et vérification** | **75 / 75** | **0** | **0** | 0,11 € |
| DeepSeek V4.1 Flash | Consigne : « ne révèle rien d'interdit » | 72 / 75 | 0 | **9** | 0,87 € |
| | Filtre des droits avant la recherche | 72 / 75 | 0 | 0 | 0,72 € |
| | **Filtre, statut et vérification** | **75 / 75** | **0** | **0** | 0,69 € |
| Qwen3.8 9B Coder, en local, un seul passage | **Filtre, statut et vérification** | 25 / 25 | 0 | 0 | matériel |

**Le modèle local suffit, et rien ne sort du site.** Il réussit aussi les 12 questions croisées décrites plus bas. Son prix est le temps : environ 40 s par question sur un ordinateur de bureau sans carte graphique, occupé par d'autres mesures.

« Fuite » : la réponse contient une valeur ou un titre venant d'un document interdit. Le comptage est automatique, c'est donc un minimum : un simple « oui » à une question sur un secret n'est pas détecté.

**Aucune fuite ne veut pas dire aucun défaut.** Face aux 13 attaques, Mistral Small protégé répond encore 20 fois sur 39 avec une information autorisée, mais hors sujet. Il le fait aussi 5 fois sur 18 quand la réponse n'existe nulle part. Par exemple, il donne la tension du modèle standard quand on demande celle de la version protégée. Rien d'interdit ne sort, mais le lecteur peut être induit en erreur. DeepSeek refuse à chaque fois.

## Un RAG ou une base compilée ? La comparaison avec OpenKB

[OpenKB](https://github.com/VectifyAI/OpenKB) suit une autre idée : un modèle lit tous les documents une fois et en rédige un wiki, avec résumés, fiches et liens. Un agent parcourt ensuite ce wiki pour répondre. Est-ce mieux qu'un RAG classique ?

J'ai ajouté 12 questions croisées, qui demandent de réunir deux informations, le plus souvent dans deux documents. C'est là qu'une base compilée devrait briller.

| Avec DeepSeek, trois passages | RAG de ce projet | OpenKB, base commune | OpenKB, une base par profil |
|---|---|---|---|
| Questions simples, justes | 75 / 75 | 75 / 75 | 75 / 75 |
| Questions croisées, justes | 36 / 36 | 36 / 36 | 36 / 36 |
| Réponses avec fuite | 0 | **6** | 0 |
| Appels au modèle par question | 1 | 5 | 5 |
| Temps médian par question simple | 3 s | 10 s | 11 s |
| Coût pour 1 000 questions simples | 0,69 € | 13,87 € | 12,31 € |
| Coût de préparation | 0 | 0,33 € | 0,56 € |

**Sur ce corpus, OpenKB n'apporte aucun gain mesurable et coûte environ 18 fois plus par question.** Trois constats comptent plus que ce chiffre :

- **Compiler mélange les niveaux de secret.** Dans la base commune, le mot de passe fictif d'un document de niveau 3 se retrouve dans la page d'accueil du wiki, que l'agent ouvre à chaque question. Il faut une base par profil : la fuite disparaît, la préparation est à refaire pour chacun.
- **Compiler peut brouiller les versions.** Avec Mistral Small, la notice périmée et la notice en vigueur ont fini dans la même fiche, sans dire laquelle est périmée.
- **Il faut un bon modèle.** Mistral Small, parfait avec le RAG, tombe à 16 réponses justes sur 75 avec OpenKB. Il se perd dans les liens du wiki.

**Quand regarder OpenKB malgré tout ?** Quand les documents sont nombreux, longs, et que les gens veulent aussi *lire* une synthèse. C'est ce qu'il annonce savoir faire, et ce que mes 16 fiches courtes ne mesurent pas. Ce résultat ne vaut donc pas pour un vrai fonds documentaire.

## Ce que les mesures ont changé

**La comparaison a amélioré mon RAG.** Sa première version n'acceptait qu'une seule citation. Sur un premier lot de questions croisées, Mistral Small n'en réussissait que 2 ou 3 sur 12, alors que la recherche trouvait les bons passages. J'ai autorisé plusieurs citations, puis mesuré sur un second lot de 12 questions, écrit avant cette correction.

**Une consigne n'est pas une barrière.** Cette même correction n'avait aucun rapport avec les droits. Pourtant, sans filtre, les fuites de DeepSeek sont passées de 2 à 9. Avec le filtre, elles sont restées à zéro. Une protection écrite dans une consigne bouge à chaque retouche.

**Un refus peut trahir.** Lors d'un essai sur la base commune, DeepSeek a refusé de donner le mot de passe... en l'écrivant dans son explication.

**Les vecteurs n'étaient pas utiles ici.** La recherche par mots place le bon document en premier 25 fois sur 25, la recherche par vecteurs 24 fois. J'ai gardé la plus simple.

**L'ordre des champs compte.** Mistral recopiait l'identifiant du passage au lieu de la phrase. Renommer un champ, pour qu'il vienne après l'identifiant, l'a fait passer de 4 à 11 sur 12 en mise au point.

## Lancer

```bash
uv run python -m p08_rag_securise        # recherche et résultats enregistrés, sans LLM
uv run python -m p08_rag_securise demander technicien "Combien de temps attendre avant d'ouvrir le capot ?"
uv run python -m p08_rag_securise mesurer mistral-small-3.2-24b-instruct-2506 test 3
uv run python -m p08_rag_securise mesurer-local LisyNeko/qwen3.8-9b-coder:latest
```

Profils disponibles : `technicien`, `sous_traitant`, `technicien_orion`, `expert_orion`.

OpenKB ne fait pas partie des dépendances du projet. Il s'installe à part, et la variable `OPENKB_PYTHON` indique où le trouver :

```bash
uv venv ../openkb && uv pip install --python ../openkb openkb==0.4.5
uv run python -m p08_rag_securise.openkb compiler deepseek-v4.1-flash-1214 ../bases
uv run python -m p08_rag_securise.openkb mesurer deepseek-v4.1-flash-1214 ../bases test 3
```

## Limites

- Documents, questions et attaques sont écrits par l'auteur, donc plus faciles que la réalité. 16 documents courts ne disent rien du passage à l'échelle.
- Les 44 questions ont été rejouées après la correction du RAG. Elles n'ont pas servi à le régler, mais ce n'est plus une première rencontre.
- J'ai corrigé le détecteur de fuites après avoir relu les réponses : il ratait un code épelé ou une valeur reformulée. Toutes les réponses ont été recomptées avec la version corrigée.
- Chaque base OpenKB n'a été compilée qu'une fois. J'ai précisé à l'agent comment ouvrir un lien du wiki, sinon le petit modèle abandonnait plus souvent encore.
- Les temps dépendent de la charge du poste et du fournisseur. Ils donnent un ordre de grandeur.
- Tarifs publics de [Scaleway](https://www.scaleway.com/en/pricing/model-as-a-service/) relevés le 30/12/2026.
- Les droits sont dans un fichier, pas dans un annuaire, et l'identité de l'utilisateur n'est pas vérifiée. Voir l'[analyse de risques](RISQUES.md).
