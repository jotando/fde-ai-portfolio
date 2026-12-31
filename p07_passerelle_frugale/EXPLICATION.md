# Comprendre la passerelle, et savoir l'expliquer

## En une minute, pour un non-technicien

Une passerelle IA est comme **le service courrier d'une usine**. Au lieu que chacun choisisse son transporteur, tout passe par un guichet. Le guichet sait ce qui n'a pas le droit de sortir, choisit le transporteur le moins cher qui fait bien le travail, et garde le courrier au chaud quand la route est coupée.

« Frugale » veut dire : ne pas envoyer un camion pour livrer une lettre.

## Le besoin

Vingt sites veulent utiliser l'IA, chacun à sa façon. La direction doit pouvoir répondre à quatre questions : combien cela coûte, quelles données sortent, que se passe-t-il quand le réseau tombe, et que faire quand un modèle disparaît du catalogue ? **Ce qu'il faut réussir :** des règles communes à un seul endroit, sans ralentir les ateliers.

## Vue d'ensemble

```mermaid
flowchart TB
    M(["Message d'atelier"]) --> A
    A["<b>1. Filtrer</b><br/>donnée sensible ?<br/>noms masqués"]
    A -->|"non"| B["<b>2. Choisir</b><br/>le moins cher<br/>qui a prouvé sa qualité"]
    A -->|"oui"| C["<b>3. Rester sur le site</b><br/>modèle local + mots-clés,<br/>deux avis d'accord"]
    B -->|"répond"| R(["Service prévenu"])
    B -. "réseau coupé" .-> C
    C -->|"accord"| R
    C -. "désaccord" .-> H(["Un humain trie"])
    C -. "désaccord, hors ligne,<br/>sans danger" .-> F["File d'attente"]
    F -. "retour du réseau" .-> B
```

## L'architecture en vues C4

Bleu foncé pour les personnes, bleu pour notre système, gris pour l'extérieur.

### Niveau 1, contexte : qui s'en sert, et avec quoi ?

*Pour tout le monde, y compris la direction.*

```mermaid
flowchart TB
    A["<b>Opérateur</b><br/>[Personne]<br/>signale un problème"]:::personne
    B["<b>Architecte IA</b><br/>[Personne]<br/>fixe seuils, budget, catalogue"]:::personne
    S["<b>Passerelle IA</b><br/>[Système]<br/>choisit qui répond,<br/>protège, journalise"]:::systeme
    L["<b>Modèle du site</b><br/>[Système externe]<br/>dans l'usine"]:::externe
    D["<b>Modèles hébergés</b><br/>[Système externe]<br/>chez un fournisseur"]:::externe
    A -->|"envoie un message"| S
    B -->|"configure, évalue"| S
    S -->|"demandes sensibles<br/>ou hors ligne"| L
    S -->|"autres demandes,<br/>noms masqués"| D
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Niveau 2, conteneurs : qu'est-ce qui tourne, et où ?

*Pour l'équipe technique. Un « conteneur » C4 est un programme ou un stockage. Cette vue montre la cible sur un site ; dans ce dépôt, tout tourne dans un seul programme.*

```mermaid
flowchart TB
    subgraph U["Site industriel"]
        P["<b>Passerelle</b><br/>[Python]"]:::conteneur
        C[("<b>Catalogue et réponses</b><br/>[TOML et JSON]<br/>tarifs, évaluations")]:::conteneur
        F[("<b>File et journal</b><br/>[en mémoire ici,<br/>base en réel]")]:::conteneur
        O["<b>Ollama</b><br/>[Système externe]<br/>modèle du site"]:::externe
    end
    H["<b>API hébergée</b><br/>[Système externe]<br/>compatible OpenAI"]:::externe
    P -->|"lit"| C
    P -->|"écrit"| F
    P -->|"HTTP + JSON,<br/>dans le site"| O
    P -->|"HTTPS + JSON,<br/>sort du site"| H
    classDef conteneur fill:#2f7fc1,color:#fff,stroke:#1f5f94
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Niveau 3, composants : comment le programme est-il organisé ?

*Pour les développeurs. Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Passerelle [Conteneur]"]
        E["<b>Évaluation</b><br/>evaluer.py<br/>politiques, coupure"]:::composant
        S["<b>Sélection</b><br/>selection.py<br/>seuil, coût, secours"]:::composant
        G["<b>Passerelle</b><br/>passerelle.py<br/>aiguillage, cache,<br/>budget, file"]:::composant
        C["<b>Confidentialité</b><br/>confidentialite.py<br/>filtre, masquage"]:::composant
        T["<b>Tri</b><br/>tri.py<br/>consigne, mots-clés"]:::composant
        D["<b>Disjoncteur</b><br/>projet 6"]:::composant
    end
    E --> S
    E --> G
    S --> G
    G --> C
    G --> T
    G --> D
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

## Ce qui se passe pour un message

```mermaid
sequenceDiagram
    autonumber
    actor O as Opérateur
    participant P as Passerelle
    participant S as Modèle du site
    participant H as Modèle hébergé
    actor T as Humain

    O->>P: message + programme
    P->>P: sensible ? masque les noms, cherche dans le cache

    alt Demande ouverte, réseau disponible
        P->>H: message masqué
        H-->>P: service, arrêt oui ou non
        P-->>O: service prévenu
    else Demande sensible, ou réseau coupé
        P->>S: message masqué, sans quitter le site
        S-->>P: service, arrêt oui ou non
        P->>P: compare avec les mots-clés
        alt Les deux avis concordent
            P-->>O: service prévenu
        else Désaccord sur une demande sensible, ou danger possible
            P-->>T: à trier
        else Désaccord sur une demande ouverte, hors ligne
            P->>P: met en file jusqu'au retour du réseau
        end
    end
```

## Les problèmes résolus

| Problème | Réponse | Où |
|---|---|---|
| Une donnée sensible part chez un fournisseur | Filtre avant tout envoi, sur l'étiquette et sur le texte | [`confidentialite.py`](confidentialite.py) |
| On paie un gros modèle pour une tâche simple | Le moins cher au-dessus du seuil de qualité | `choisir` dans [`selection.py`](selection.py) |
| Le réseau tombe | Modèle du site, puis file d'attente | [`passerelle.py`](passerelle.py) |
| Un message de danger attend dans la file | Il va tout de suite à un humain | `_ouverte` |
| Un modèle est retiré du catalogue | Le suivant prend sa place, déjà évalué | `choisir(retires=…)` |
| Un programme envoie des messages en boucle | Cache, puis budget | `Passerelle` |

## Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Un point d'entrée unique** | Une règle dans chaque outil | Une règle se corrige une fois, et tout est compté au même endroit |
| Confidentialité par **règles écrites** | Demander à un modèle | Il faudrait déjà lui envoyer la donnée. Une règle se relit |
| Le **moins cher au-dessus d'un seuil** mesuré | Le meilleur modèle partout | Un modèle treize fois plus cher ne triait pas mieux |
| **Pas de vote** entre modèles hébergés | Cascade avec vote | Essayée, plus chère et moins juste. Retirée |
| **Deux avis** sur le site : modèle et mots-clés | Modèle local seul | Leurs erreurs diffèrent. Le désaccord indique quand appeler un humain |
| **File d'attente** en cas de coupure | Répondre quand même | Une réponse incertaine peut attendre, sauf un danger |
| **Réponses enregistrées**, puis rejouées | Appeler les modèles à chaque essai | Toutes les politiques sont comparées sur la même base, sans clé et sans coût |

## Les notions à maîtriser

- **Passerelle IA (AI gateway) :** point d'entrée unique vers tous les modèles. Elle porte les règles communes : accès, coût, confidentialité, traces.
- **Routage de modèles :** choisir un modèle par demande. Il faut le mesurer, car un routage compliqué peut faire pire qu'un seul bon modèle.
- **Cascade :** commencer petit et passer au gros en cas de doute. Utile seulement si le gros est vraiment meilleur et si le doute est bien détecté. Ici, aucune des deux conditions n'est remplie.
- **Edge :** faire tourner le modèle près de l'usage, ici dans l'usine. On y gagne confidentialité et continuité, on y perd en qualité ou en vitesse.
- **FinOps :** suivre et réduire le coût. On compte le coût réel par demande utile, pas le prix affiché au token.
- **Tokens de réflexion :** texte produit par certains modèles avant de répondre. Invisible pour l'utilisateur, mais facturé.
- **Mode dégradé :** ce que le système fait quand une partie est en panne. On le conçoit avant la panne.
- **Rejeu :** enregistrer les réponses une fois, puis comparer autant de politiques qu'on veut, sur la même base et sans payer à nouveau.

## Questions probables en entretien

**Pourquoi ne pas tout faire en local ?**
Parce qu'il faut du matériel sur chaque site et que la qualité est à vérifier. Le local est ici réservé à ce qui l'exige : données sensibles et coupures.

**Pourquoi ne pas laisser un modèle décider si une donnée est sensible ?**
Il faudrait la lui envoyer pour le savoir, et il peut se tromper sans trace. Une règle écrite se relit et se teste.

**Combien votre passerelle fait-elle économiser ?**
Peu en euros sur ce cas, et je le dis : environ 2 000 € par an pour 10 000 messages par jour. Sa valeur est surtout dans ce qui ne sort pas du site et dans ce qui continue quand le réseau tombe.

**Pourquoi l'avoir écrite, alors qu'il existe des produits ?**
Pour montrer les décisions. En production, je regarderais d'abord une passerelle existante, et je garderais le filtre métier et la sélection par la mesure.

**Avez-vous testé un vrai modèle local ?**
Oui, un modèle de 9 milliards de paramètres sur un simple ordinateur, pas dans une vraie usine. Seul, il se trompe sur 4 demandes sensibles sur 15. Avec les mots-clés comme second avis, 10 sont traitées sans erreur et 5 vont à un humain.

**Pourquoi le double avis marche-t-il sur le site, et pas pour les modèles hébergés ?**
Parce que l'issue d'un désaccord est différente. Sur le site, il mène à un humain : le second avis ne peut que freiner. Dans la cascade, il servait à trancher : deux avis faibles pouvaient battre un avis juste.

**Quelle a été la principale erreur ?**
Avoir cru qu'une cascade avec vote serait meilleure. Elle était plus chère et moins juste. Je l'ai retirée.
