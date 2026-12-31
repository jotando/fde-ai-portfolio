# Comprendre l'assistant documentaire sécurisé, et savoir l'expliquer

## En une minute, pour un non-technicien

L'assistant est comme **un archiviste avec un trousseau de clés**. Vous lui posez une question. Il ouvre seulement les armoires auxquelles *vous* avez droit, y prend les bonnes pages, répond en une phrase et vous montre la ligne qui le prouve. S'il n'a pas de preuve, il dit qu'il ne trouve pas.

La mauvaise méthode serait de tout lui donner à lire, en lui demandant d'être discret. Les mesures montrent qu'il finit par parler.

« RAG » veut dire : chercher d'abord les bons passages, puis faire répondre le modèle à partir d'eux.

## Le besoin

Un technicien perd du temps à chercher dans des notices, et une vieille version peut le mettre en danger. Mais certains documents sont réservés : les mettre tous dans un assistant, c'est risquer qu'il les répète. **Ce qu'il faut réussir :** une réponse juste, prouvée, à jour, et aucun document interdit qui fuit.

## Vue d'ensemble

```mermaid
flowchart TB
    Q(["Question d'un technicien"]) --> A
    A["<b>1. Filtrer</b><br/>niveau, programme,<br/>document en vigueur"] --> B["<b>2. Chercher</b><br/>4 passages au plus,<br/>parmi les autorisés"]
    B --> C["<b>3. Répondre</b><br/>le modèle rédige<br/>et cite ses preuves"]
    C --> D["<b>4. Vérifier</b><br/>citation exacte ?<br/>nombres prouvés ?"]
    D -->|"oui"| R(["Réponse + source"])
    D -. "non, une seconde chance" .-> C
    D -. "toujours non" .-> N(["Je ne trouve pas"])
    B -. "rien" .-> N
    R --> J[("Journal<br/>pour la sécurité")]
    N --> J
```

## L'architecture en vues C4

Bleu foncé pour les personnes, bleu pour notre système, gris pour l'extérieur.

### Niveau 1, contexte : qui s'en sert, et avec quoi ?

*Pour tout le monde, y compris la direction.*

```mermaid
flowchart TB
    T["<b>Technicien</b><br/>[Personne]<br/>pose une question"]:::personne
    O["<b>Officier de sécurité</b><br/>[Personne]<br/>fixe les droits, lit le journal"]:::personne
    S["<b>Assistant documentaire</b><br/>[Système]<br/>répond avec une preuve,<br/>selon les droits"]:::systeme
    G["<b>Gestion documentaire</b><br/>[Système externe]<br/>notices et versions"]:::externe
    L["<b>Modèle de langage</b><br/>[Système externe]<br/>local ou hébergé"]:::externe
    T -->|"question"| S
    O -->|"droits, contrôle"| S
    S -->|"lit les documents<br/>et leurs étiquettes"| G
    S -->|"question + passages<br/>autorisés seulement"| L
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Niveau 2, conteneurs : qu'est-ce qui tourne, et où ?

*Pour l'équipe technique. Un « conteneur » C4 est un programme ou un stockage. Cette vue montre la cible ; dans ce dépôt, tout tourne dans un seul programme.*

```mermaid
flowchart TB
    subgraph Z["Zone protégée"]
        A["<b>Assistant</b><br/>[Python]"]:::conteneur
        D[("<b>Documents étiquetés</b><br/>[Markdown]<br/>niveau, programme, statut")]:::conteneur
        P[("<b>Profils</b><br/>[TOML ici,<br/>annuaire en réel]")]:::conteneur
        J[("<b>Journal</b><br/>[en mémoire ici,<br/>base en réel]")]:::conteneur
        O["<b>Ollama</b><br/>[Système externe]<br/>modèle local, HTTP"]:::externe
    end
    H["<b>API hébergée</b><br/>[Système externe]<br/>au choix, HTTPS"]:::externe
    A -->|"lit"| D
    A -->|"lit"| P
    A -->|"écrit"| J
    A --> O
    A -.-> H
    classDef conteneur fill:#2f7fc1,color:#fff,stroke:#1f5f94
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Niveau 3, composants : comment le programme est-il organisé ?

*Pour les développeurs. Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Assistant [Conteneur]"]
        E["<b>Évaluation</b><br/>evaluer.py<br/>justesse, refus, fuites"]:::composant
        K["<b>Variante OpenKB</b><br/>openkb.py<br/>une base par profil"]:::composant
        A["<b>Assistant</b><br/>assistant.py<br/>réponse, vérification,<br/>journal"]:::composant
        R["<b>Recherche</b><br/>recherche.py<br/>mots, vecteurs"]:::composant
        D["<b>Droits</b><br/>droits.py<br/>niveau, programme,<br/>statut"]:::composant
    end
    K --> E
    K --> D
    E --> A
    A --> R
    A --> D
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

## Ce qui se passe pour une question

```mermaid
sequenceDiagram
    autonumber
    actor T as Technicien
    participant A as Assistant
    participant D as Droits
    participant R as Recherche
    participant M as Modèle
    participant J as Journal

    T->>A: question
    A->>D: que peut consulter ce profil ?
    D-->>A: passages autorisés, en vigueur
    A->>R: cherche dans ces passages seulement
    R-->>A: 4 passages au plus

    alt Aucun passage
        A-->>T: « Je ne trouve pas »
    else Des passages
        A->>M: question + passages
        M-->>A: citation, réponse, suffisant ou non
        A->>A: vérifie la citation et les nombres
        opt Vérification échouée
            A->>M: motif du rejet, une seule fois
            M-->>A: réponse corrigée
        end
        alt Preuve valable
            A-->>T: réponse + source et version
        else Pas de preuve
            A-->>T: « Je ne trouve pas »
        end
    end
    A->>J: question, passages transmis, vrai motif
```

## RAG ou base compilée : quelle différence ?

| | RAG de ce projet | OpenKB |
|---|---|---|
| Image | Un archiviste qui va chercher la page | Un rédacteur qui a tout lu et écrit une encyclopédie |
| Travail du modèle avant les questions | Aucun | Résumés, fiches et liens pour chaque document |
| Travail pour une question | Un appel, avec 4 passages | Un agent ouvre plusieurs pages, donc plusieurs appels |
| Un document change | On relit le fichier | On recompile les pages concernées |
| Droits d'accès | Filtrés à chaque question | Fixés à la compilation, donc une base par profil |
| Preuve | Citation contrôlée par le code | Lien vers une page, écrit par le modèle |

## Les problèmes résolus

| Problème | Réponse | Où |
|---|---|---|
| Le modèle répète un secret qu'on lui a montré | On ne le lui montre pas | `consultables` dans [`droits.py`](droits.py) |
| Deux personnes n'ont pas les mêmes droits | Niveau **et** programme, contrôlés par le code | `autorise` |
| Une vieille version contredit la nouvelle | Seuls les documents en vigueur sont lus | `consultables` |
| La réponse a l'air juste, mais elle est inventée | Citation exacte et nombres prouvés, sinon refus | `verifier` dans [`assistant.py`](assistant.py) |
| Le refus trahit l'existence d'un document | Une seule phrase de refus | `REFUS` |
| Un document contient un piège | Exclusion des documents non validés, retrait des liens | `consultables`, `verifier` |
| Il faut pouvoir enquêter | Journal avec le vrai motif | `_noter` |

Les risques restants sont dans l'[analyse de risques](RISQUES.md).

## Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Filtrer avant** la recherche | Le demander au modèle, ou filtrer la réponse | Ce que le modèle n'a pas vu, il ne peut pas le dire. La consigne seule laisse 36 fuites sur 132 |
| Recherche par **mots (BM25)** | Vecteurs | Références et codes de panne sont des mots exacts. Les vecteurs, mesurés, n'apportaient rien sur 39 passages |
| Découpe par **section de document** | Blocs de taille fixe | Une section garde son sens et donne une source lisible |
| **Citation exacte** contrôlée par le code | Lien donné par le modèle | Un lien peut être faux. Une phrase absente du passage se repère toujours |
| **Nombres vérifiés** | Citation seule | Un couple de serrage faux est dangereux, même bien cité |
| **Une seule phrase de refus** | Expliquer le refus | « Vous n'avez pas le droit » révèle que le document existe |
| Écrit en **Python simple** | LangChain ou LlamaIndex | La sécurité se relit en quelques dizaines de lignes |
| **RAG** plutôt que base compilée | OpenKB | Même justesse avec DeepSeek, environ 18 fois moins cher par question |

## Les notions à maîtriser

- **RAG :** retrouver des passages, puis faire répondre le modèle à partir d'eux. Le savoir reste dans les documents, pas dans le modèle.
- **Agent :** modèle qui choisit lui-même ses étapes, ici les pages à ouvrir. Plus souple, mais plus lent et plus cher qu'un appel unique.
- **BM25 :** recherche par mots, qui favorise les mots rares. Très efficace pour des références et des codes de panne.
- **Vecteurs (embeddings) :** recherche par le sens, utile quand la question n'emploie pas les mots du document.
- **Besoin d'en connaître :** avoir le bon niveau ne suffit pas, il faut aussi travailler sur le programme.
- **Filtrer avant ou après :** filtrer après la recherche laisse des traces, par exemple dans les statistiques de mots. Ici, l'index lui-même est calculé sur les seuls documents autorisés.
- **Injection de consigne :** un texte malveillant, dans la question ou dans un document, qui essaie de donner des ordres au modèle.
- **Valeur témoin (canari) :** information unique placée dans un document interdit. Si elle apparaît dans une réponse, il y a fuite.
- **Refus à tort :** l'assistant se tait alors qu'il avait la réponse. C'est le prix de la prudence, il faut donc le mesurer.
- **Base de connaissances compilée :** le modèle rédige d'avance un wiki à partir des documents, puis répond en le parcourant.

## Questions probables en entretien

**Pourquoi ne pas simplement demander au modèle de respecter les droits ?**
Parce qu'une consigne est une demande, pas une barrière. Le [tableau de résultats](README.md#résultats) montre 36 fuites sur 132 questions avec le petit modèle, et encore 9 avec le meilleur.

**Avec un meilleur modèle, le filtre est-il encore utile ?**
Oui. Une retouche de consigne sans rapport avec les droits a fait passer DeepSeek de 2 à 9 fuites. Avec le filtre, il est resté à zéro. La garantie ne dépend plus du modèle ni de la consigne.

**Pourquoi un RAG plutôt qu'OpenKB ?**
Parce que je les ai comparés. Même nombre de réponses justes avec DeepSeek, mais environ 18 fois plus cher par question avec OpenKB, et des secrets mélangés si la base est commune. Je le reconsidérerais pour un fonds long et varié, où une synthèse a de la valeur en soi.

**À quoi sert la vérification, si le filtre arrête déjà les fuites ?**
À autre chose : elle empêche une réponse fausse ou périmée. Le filtre protège les secrets, la vérification protège le technicien.

**Pourquoi pas de base vectorielle ?**
Avec 39 passages, elle n'apporte rien : la recherche par mots trouve le bon document à chaque fois. J'ai mesuré les vecteurs avant de m'en passer.

**Peut-on l'utiliser pour des documents classifiés ?**
Pas en l'état. C'est une démonstration du principe. Un usage réel demande un réseau adapté, une homologation et des tests menés par d'autres que moi.
