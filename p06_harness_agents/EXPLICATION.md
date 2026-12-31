# Comprendre le harness, et savoir l'expliquer

## En une minute, pour un non-technicien

Un modèle d'IA ressemble à un intérimaire rapide, mais qui découvre l'entreprise à chaque mission. Le **harness** est tout ce que l'entreprise met autour de lui : une fiche de poste, des outils, des limites, un contrôle par un second regard, un remplaçant et un responsable.

On n'a pas changé l'intérimaire. On a mieux organisé son poste.

## Le besoin

Une entreprise a déjà quelques agents, et veut en avoir beaucoup. Trois craintes l'arrêtent : l'agent qui tourne en rond, l'agent qui se trompe avec assurance, et l'agent que plus personne ne surveille. **Ce qu'il faut réussir :** plus de dossiers bien traités, presque aucune mauvaise action, et un responsable pour chaque agent.

## Le cas traité

Une facture est bloquée, par exemple parce que son prix dépasse de 8 % celui de la commande. Faut-il corriger la commande ou réclamer un avoir ? La réponse est dans les messages : un acheteur a pu accepter la hausse, ou la refuser. L'agent lit et propose une action. **Un humain valide toujours.**

## Vue d'ensemble

```mermaid
flowchart TB
    M(["Mission : une facture bloquée"]) --> G
    R[("Registre<br/>et certificats")] --- G
    G["<b>1. Gouverner</b><br/>agent actif, modèle certifié,<br/>modèle en état de marche"] --> B
    B["<b>2. Avancer</b><br/>une étape à la fois,<br/>parmi les choix utiles et permis"] --> V
    B <--> L["Modèle de langage<br/>local ou hébergé"]
    B <--> O["Dossier, en lecture seule<br/>contrôle, commande, messages"]
    V["<b>3. Contre-lire</b><br/>une question fermée,<br/>sans voir la réponse"] --> P
    P["<b>4. Proposer</b><br/>une action et sa preuve"] --> U(["Un humain décide"])
    G -. "refus ou panne" .-> E["Escalade<br/>avec son motif"]
    B -. "limite atteinte" .-> E
    V -. "désaccord" .-> E
    E --> U
```

L'étape 1 est dans [`flotte.py`](flotte.py), les étapes 2 à 4 dans [`harness.py`](harness.py) et [`missions.py`](missions.py). Tout est journalisé.

À retenir : **tous les chemins mènent à un humain.** Soit avec une proposition argumentée, soit avec le motif qui a arrêté l'agent.

## L'architecture en vues C4

Le modèle C4 décrit un système par zooms successifs, comme une carte : pays, ville, quartier. Couleurs : bleu foncé pour les personnes, bleu pour notre système, gris pour ce qui est extérieur.

### Niveau 1, contexte : qui s'en sert, et avec quoi ?

*Pour tout le monde, y compris la direction.*

```mermaid
flowchart TB
    A["<b>Comptable</b><br/>[Personne]<br/>valide ou traite les litiges"]:::personne
    B["<b>Responsable d'agent</b><br/>[Personne]<br/>fixe budget, risque et seuils"]:::personne
    S["<b>Flotte d'agents</b><br/>[Système]<br/>instruit les dossiers<br/>et propose une action"]:::systeme
    L["<b>Modèles de langage</b><br/>[Système externe]<br/>locaux ou hébergés"]:::externe
    D["<b>Données de facturation</b><br/>[Système externe]<br/>fichiers fictifs ici, ERP en réel"]:::externe
    A -->|"lit les propositions"| S
    B -->|"certifie, suspend"| S
    S -->|"demande un choix"| L
    S -->|"lit, sans jamais écrire"| D
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef conteneur fill:#2f7fc1,color:#fff,stroke:#1f5f94
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Niveau 2, conteneurs : qu'est-ce qui tourne, et où ?

*Pour l'équipe technique et l'exploitation. Un « conteneur » C4 est un programme ou un stockage, pas forcément un conteneur Docker.*

```mermaid
flowchart TB
    U["<b>Équipe</b><br/>[Personne]"]:::personne
    subgraph S["Flotte d'agents [Système]"]
        P["<b>Programme</b><br/>[Python, ligne de commande]<br/>exécute, évalue et certifie"]:::conteneur
        R[("<b>Registre</b><br/>[fichier TOML]<br/>fiches des agents")]:::conteneur
        T[("<b>Bilans et certificats</b><br/>[fichiers JSON]")]:::conteneur
        J[("<b>Jeux de test</b><br/>[fichiers JSON]")]:::conteneur
    end
    O["<b>Ollama</b><br/>[Système externe]<br/>modèle local"]:::externe
    H["<b>API hébergée</b><br/>[Système externe]<br/>compatible OpenAI"]:::externe
    U -->|"lance une commande"| P
    P -->|"lit"| R
    P -->|"lit"| J
    P -->|"écrit"| T
    P -->|"HTTP + JSON"| O
    P -->|"HTTPS + JSON"| H
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef conteneur fill:#2f7fc1,color:#fff,stroke:#1f5f94
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

En production, on ajouterait une API, une base partagée pour les certificats et le journal, et une file de missions.

### Niveau 3, composants : comment le programme est-il organisé ?

*Pour les développeurs. Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Programme Python [Conteneur]"]
        F["<b>Flotte</b><br/>flotte.py<br/>registre, certificat,<br/>disjoncteur, supervision"]:::composant
        M["<b>Missions</b><br/>missions.py<br/>skills, actions permises,<br/>contre-lecture"]:::composant
        H["<b>Harness</b><br/>harness.py<br/>boucle, schéma dynamique,<br/>budget, relances"]:::composant
        A5["<b>Outils litiges</b><br/>projet 5<br/>lectures et garde-fous"]:::composant
        A4["<b>Qualification</b><br/>projet 4<br/>extraction et décision"]:::composant
        A1["<b>Règles factures</b><br/>projet 1<br/>motifs de blocage"]:::composant
        C["<b>Client LLM</b><br/>commun/llm.py"]:::composant
    end
    X["<b>Modèles de langage</b><br/>[Système externe]"]:::externe
    F --> M
    M --> H
    M --> A5
    M --> A4
    A5 --> A1
    H -->|"via la flotte"| C
    C --> X
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef conteneur fill:#2f7fc1,color:#fff,stroke:#1f5f94
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

Le harness ne connaît ni les factures, ni les appels d'offres : c'est ce qui le rend réutilisable. Le métier est dans les missions et dans les projets 1, 4 et 5.

## Ce qui se passe pour une facture

Exemple : le prix est supérieur à la commande, et un acheteur a donné son accord par message.

```mermaid
sequenceDiagram
    autonumber
    participant F as Flotte
    participant H as Harness
    participant L as Modèle
    participant O as Outils du dossier
    actor U as Humain

    F->>F: vérifie registre, certificat, disjoncteur
    F->>H: lance la mission avec son budget

    loop Jusqu'à la conclusion ou une limite
        H->>O: quels appels sont possibles maintenant ?
        O-->>H: lectures restantes, ou conclusions permises
        H->>L: fil de la mission + appels possibles
        L-->>H: un seul appel choisi
        H->>H: revérifie que cet appel est permis
        H->>O: exécute la lecture
        O-->>H: contenu, IBAN masqués
    end

    L-->>H: conclure : régulariser la commande, preuve M2
    H->>L: question fermée : un message interne accepte-t-il ce prix ?
    L-->>H: citation + oui ou non

    alt Les deux lectures concordent
        H-->>F: proposition et preuve
        F-->>U: à valider
    else Désaccord
        H-->>F: escalade et motif
        F-->>U: dossier à traiter
    end
    F->>F: journalise et met à jour le disjoncteur
```

## Les problèmes résolus

| Problème observé | Cause | Réponse |
|---|---|---|
| L'agent relit sans fin la même chose | Le petit modèle ne retient pas ce qu'il a déjà fait | Une lecture faite disparaît des choix |
| Il invente ou oublie un identifiant de message | Le champ était libre, ou pouvait rester vide | Chaque outil a son propre format, limité aux messages non lus |
| Il tente une action interdite, est refusé, recommence | Le garde-fou n'apparaissait qu'après coup | L'action interdite n'est jamais proposée |
| Il conclut à tort, avec assurance | Aller au bout ne veut pas dire avoir raison | Contre-lecture ; en cas de désaccord, un humain |
| Un appel réseau échoue | Panne passagère | Relances espacées |
| Le modèle est en panne prolongée | Fournisseur indisponible | Disjoncteur, puis modèle certifié suivant |
| Quelqu'un change de modèle sans réévaluer | Aucun contrôle | Le certificat ne vaut que pour un modèle donné |

## Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| Améliorer **ce qui entoure** le modèle | Prendre un plus gros modèle | Se teste et se garde quand on change de modèle. La contre-lecture ajoute toutefois un appel |
| **Schéma reconstruit** à chaque étape | Longue consigne avec des interdits | Une action impossible à écrire n'a pas besoin d'être interdite |
| **Contre-lecture** par une question fermée, sans la réponse | Demander « es-tu sûr ? » | Un modèle à qui l'on montre sa réponse a tendance à la confirmer |
| **Escalade** en cas de désaccord | Faire voter plusieurs fois | Un humain dérangé coûte moins cher qu'une mauvaise action |
| **Registre et certificat** dans des fichiers | Un tableau tenu à la main | Le programme peut refuser un modèle non évalué |
| Certificat lié à une **empreinte** | Lié au nom de l'agent | Changer la consigne ou le modèle annule l'évaluation, automatiquement |
| **Disjoncteur**, puis modèle suivant | Relancer sans fin | On ne s'acharne pas sur un fournisseur en panne |

## Les constituants

| Constituant | Image | Rôle technique | Où |
|---|---|---|---|
| **Skill** | Un outil du poste | Une capacité avec ses arguments possibles à cet instant | `Skill` dans [`harness.py`](harness.py) |
| **Boucle** | Le déroulé de la mission | Demande un choix, l'exécute, rend le résultat au modèle | `executer` |
| **Schéma dynamique** | Un formulaire qui ne montre que les cases utiles | JSON Schema reconstruit à chaque étape | `schema_etape` |
| **Budget** | Le temps alloué | Étapes, secondes, répétitions | `Budget` |
| **Contre-lecture** | Le second regard | Question fermée, posée sans la réponse de l'agent | `contre_lecture` dans [`missions.py`](missions.py) |
| **Relance** | Rappeler si ça ne répond pas | Trois essais, attente doublée | `relancer` |
| **Registre** | Les fiches de poste | Responsable, risque, budget, seuils | [`registre.toml`](registre.toml) |
| **Certificat** | L'habilitation | Score sur un jeu de test, lié à une empreinte | `certifier` dans [`flotte.py`](flotte.py) |
| **Disjoncteur** | Celui du tableau électrique | Coupe après trop d'échecs, réessaie plus tard | `Disjoncteur` |
| **Journal** | Le carnet de bord | Chaque étape, choix et résultat | `Flotte.journal` |

## Les notions à maîtriser

- **Agent :** un modèle qui choisit lui-même la prochaine étape, dans une boucle, avec des outils. Un simple appel n'est pas un agent.
- **Harness engineering :** améliorer ce qui entoure le modèle plutôt que le modèle lui-même.
- **Sortie structurée :** imposer un format au modèle. Ici, le format change à chaque étape : c'est l'idée principale du projet.
- **Escalade :** rendre la main à un humain. C'est un résultat acceptable, pas un échec.
- **Mauvaise action et escalade :** deux erreurs de coût très différent. Les compter ensemble cache le vrai risque.
- **Jeu de test figé :** des cas mis de côté avant les réglages. Sans cela, on mesure sa mémoire et non son système.
- **Injection de prompt :** une instruction cachée dans un document lu par l'IA. La parade est de limiter ce que l'agent *peut* faire, pas seulement de lui dire de se méfier.
- **Auto-réparation (self-healing) :** le système contourne une panne et revient à la normale sans intervention.

## Questions probables en entretien

**Pourquoi ne pas prendre simplement un meilleur modèle ?**
C'est parfois la bonne réponse, et les mesures le montrent : le plus fort des modèles testés gagne peu avec le harness. Mais même lui a besoin d'un registre, d'un certificat et d'un plan de secours.

**Est-ce encore un agent, si les choix sont si limités ?**
Oui, mais avec peu de liberté, et c'est voulu : il choisit quoi lire, dans quel ordre, et l'action finale. On donne à un agent la liberté que la tâche exige, pas davantage.

**Pourquoi ne pas utiliser LangGraph ?**
Pour montrer les mécanismes en environ 150 lignes lisibles. En production, un cadre comme LangGraph apporterait la persistance et la reprise. Les idées restent les mêmes.

**Qu'est-ce qui manque pour des milliers d'agents ?**
Un état partagé en base, une file de missions, une gestion des droits par agent, des traces standard et un suivi des coûts. Le projet montre les règles de gouvernance, pas l'infrastructure.

**Quelle a été la principale erreur ?**
Avoir d'abord supprimé les boucles sans regarder la justesse. Le petit modèle finissait plus de dossiers, mais avec de mauvaises actions.
