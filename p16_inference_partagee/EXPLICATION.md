# Comprendre la plateforme partagée, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Imaginez **une caisse de supermarché**. Une personne arrive avec trois chariots pleins, et tout le monde attend derrière elle. On peut ouvrir dix caisses. On peut aussi créer une file pour les petits paniers. La seconde idée coûte moins cher et marche mieux.

| Qui | Sa question |
|---|---|
| L'agent d'accueil | Aurai-je une réponse pendant que l'usager est devant moi ? |
| Le service des archives | Mes 3 000 documents seront-ils faits aujourd'hui ? |
| La DSI | Combien de serveurs faut-il acheter ? |
| La direction | Pourquoi héberger nous-mêmes ? |

**Pourquoi une plateforme souveraine ?** Pour que les données des usagers restent sur des serveurs maîtrisés. La contrepartie : le nombre de serveurs est fixe. On ne peut pas en louer mille de plus pendant une heure, donc il faut bien les partager.

## 2. La solution

```mermaid
flowchart TB
    A(["Demande d'un service"]) --> T{"<b>1. Une personne<br/>attend-elle ?</b>"}
    T -->|"oui"| I["File interactive<br/>de ce service"]
    T -->|"non"| F["File de fond<br/>de ce service"]
    I --> C{"<b>2. Une place se libère</b>"}
    F --> C
    C -->|"d'abord"| P["Le service interactif<br/>qui occupe le moins de places"]
    C -->|"ensuite, si plus d'un quart<br/>des places est libre"| B["Le travail de fond"]
    P --> S["<b>3. Serveur</b><br/>le moins chargé"]
    B --> S
    S --> R(["Réponse"])
```

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Agents publics</b><br/>[Personne]<br/>cinq services"]:::personne
    D["<b>DSI</b><br/>[Personne]<br/>dimensionne, surveille"]:::personne
    S["<b>Plateforme de modèles</b><br/>[Système]<br/>partage les places<br/>entre services"]:::systeme
    L["<b>Traitements de fond</b><br/>[Système externe]<br/>archives, courriers"]:::externe
    U -->|"question"| S
    L -->|"lots de documents"| S
    D -->|"règle et parc"| S
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

*Le projet simule cette plateforme. Il ne la déploie pas.*

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Simulateur [Conteneur]"]
        M["<b>Incidents et parc</b><br/>__main__.py"]:::composant
        S["<b>Simulation</b><br/>simuler<br/>avance par pas de 0,1 s"]:::composant
        T["<b>Trafic</b><br/>trafic<br/>demandes au hasard"]:::composant
        A["<b>Attente</b><br/>Attente<br/>la règle de passage"]:::composant
        C[("<b>Hypothèses</b><br/>plateforme.toml")]:::composant
    end
    M --> S
    S --> T
    S --> A
    S --> C
    T --> C
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### Un programme qui boucle, avec la règle de partage

```mermaid
sequenceDiagram
    autonumber
    participant E as Programme des écoles
    participant P as Plateforme
    participant S as Serveurs
    actor A as Agent de la santé
    loop 12 demandes par seconde
        E->>P: demande « interactive »
    end
    P->>S: remplit les places libres
    A->>P: une question
    P->>P: écoles : beaucoup de places, santé : presque aucune
    S-->>P: une place se libère
    P->>S: la question de la santé passe d'abord
    S-->>A: premier mot rapidement
    Note over E,P: les écoles attendent dans leur propre file
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Simuler d'abord** | Acheter, puis voir | Une heure de panne se rejoue en quelques secondes, sans serveur ni usager gêné |
| **Mesurer l'attente du premier mot** | Le temps total | C'est ce que ressent une personne : ensuite, elle lit pendant que le texte arrive |
| Objectif sur **95 % des demandes** | La moyenne | Une moyenne de 2 secondes peut cacher un usager sur dix qui attend une minute |
| **Compter les victimes**, pas le fautif | Tout mélanger | La question est : un service peut-il gêner les autres ? |
| **Partage par service** | Priorité seule | Une étiquette se trompe ou se triche. Une consommation se constate |
| **Un quart de places en réserve** face au fond | Tout remplir | Une réponse commencée n'est pas interrompue. Sans réserve, une personne attendrait qu'une place se libère |
| **Un seul modèle de serveur simple** | Un simulateur très détaillé | Je compare des règles. Pour des chiffres absolus, il faut de toute façon mesurer |
| Une demande **jamais servie compte** | L'ignorer | Sinon, une plateforme bloquée aurait d'excellents délais |

**Comment un serveur de modèles partage-t-il son temps ?** Il écrit plusieurs réponses à la fois, un mot pour chacune à chaque tour. Plus il y a de réponses en cours, plus chacune avance lentement, mais plus le total produit est élevé. Le nombre de places fixe ce compromis.

## Les notions à maîtriser

- **Inférence :** faire répondre un modèle déjà entraîné. À distinguer de l'entraînement.
- **Traitement par lots continu (continuous batching) :** une nouvelle réponse commence dès qu'une place se libère, sans attendre la fin des autres.
- **TTFT :** temps jusqu'au premier mot. Il dépend surtout de la file et de la longueur de la question.
- **Percentile 95 :** la valeur que 95 % des demandes ne dépassent pas.
- **Objectif de service (SLO) :** une promesse mesurable, comme « 95 % en moins de 3 secondes ».
- **Voisin bruyant :** un utilisateur qui dégrade le service des autres.
- **Partage équitable :** servir d'abord celui qui a le moins reçu.
- **N + 1 :** garder un serveur de plus que nécessaire, pour en perdre un sans arrêt.

## Questions probables en entretien

**Combien de serveurs recommandez-vous ?**
Aucun nombre avant un essai de charge. Avec mes hypothèses, deux : un pour la charge, un pour la panne. Ce que je défends, c'est l'ordre : la règle de passage d'abord, les achats ensuite.

**Comment feriez-vous l'essai de charge ?**
Avec le vrai modèle, de vraies longueurs de textes, et une charge augmentée par paliers. J'en tire les quatre valeurs du fichier, puis je vérifie que la simulation reproduit l'essai.

**Avec quel outil mettre cette règle en place ?**
Une passerelle devant les serveurs, comme celle du [projet 7](../p07_passerelle_frugale/) : elle connaît le service appelant et tient les files. Les serveurs de modèles proposent aussi des priorités, à vérifier selon la version.

**Le partage est-il toujours juste ?**
Il est égal, pas forcément juste. Un service d'urgence mérite peut-être plus qu'un cinquième. On ajoute alors un poids par service, et cette décision revient à la direction, pas à la technique.

**Avez-vous exploité une telle plateforme sur GPU ?**
Pas dans ce projet : c'est une simulation. Elle montre comment je raisonne avant d'engager un budget.
