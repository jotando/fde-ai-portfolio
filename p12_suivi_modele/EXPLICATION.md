# Comprendre le suivi d'un modèle, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Un modèle est comme **un GPS dont la carte date du jour de l'achat**. Il reste sûr de lui quand les routes changent. Il faut donc vérifier régulièrement que la carte correspond au terrain, et n'installer une nouvelle carte que si elle est meilleure.

Deux ennuis très différents se ressemblent :

| | Le monde change (dérive) | Un fichier se casse (incident) |
|---|---|---|
| Exemple | Les voitures électriques se répandent | Le kilométrage arrive en mètres |
| Vitesse | Des mois | Du jour au lendemain |
| Bonne réaction | Réapprendre | **Surtout ne pas** réapprendre dessus, neutraliser et prévenir |

**Ce qu'il faut réussir :** garder un coût bas, voir les ennuis avant le client, et pouvoir expliquer chaque changement de version.

## 2. La solution

```mermaid
flowchart TB
    F(["Déclarations du mois"]) --> V{"<b>1. Vraisemblable ?</b><br/>valeur typique<br/>x 3 ou / 3"}
    V -->|"non"| N["Neutraliser la colonne<br/>et prévenir"]
    V -->|"oui"| P["Mesurer la dérive"]
    N --> M["<b>2. Décider</b><br/>modèle en service"]
    P --> M
    M --> D(["Expert, ou gestion simple"])
    D -. "deux mois plus tard" .-> Y["<b>3. Réponses connues</b>"]
    Y --> C["<b>4. Entraîner</b><br/>un remplaçant"]
    C --> J{"<b>5. Comparer</b><br/>sur un mois<br/>qu'il n'a pas vu"}
    J -->|"au moins 2 % de mieux"| S["Mise en service<br/>+ ligne au journal"]
    J -.->|"sinon"| G["On ne change rien"]
    S --> M
```

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    G["<b>Gestionnaire</b><br/>[Personne]<br/>reçoit l'orientation"]:::personne
    R["<b>Responsable du modèle</b><br/>[Personne]<br/>lit les alertes et le journal"]:::personne
    S["<b>Tri des sinistres suivi</b><br/>[Système]<br/>décide, surveille,<br/>se renouvelle"]:::systeme
    D["<b>Déclarations</b><br/>[Système externe]<br/>partenaires, assurés"]:::externe
    E["<b>Dossiers clos</b><br/>[Système externe]<br/>était-ce complexe ?"]:::externe
    S -->|"orientation"| G
    S -->|"alertes"| R
    D -->|"chaque mois"| S
    E -->|"deux mois plus tard"| S
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Banc d'essai [Conteneur]"]
        M["<b>Comparaison</b><br/>__main__.py<br/>20 tirages en parallèle"]:::composant
        I["<b>Simulation</b><br/>simulation.py<br/>deux ans, quatre politiques"]:::composant
        S["<b>Suivi</b><br/>suivi.py<br/>contrôles, comparaison,<br/>journal"]:::composant
        D["<b>Données</b><br/>donnees.py<br/>dérive et panne"]:::composant
    end
    M --> I
    I --> S
    I --> D
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### Le mois où le fichier se casse

```mermaid
sequenceDiagram
    autonumber
    participant P as Partenaire
    participant S as Suivi
    participant M as Modèle en service
    actor R as Responsable
    P->>S: déclarations, kilométrage en mètres
    S->>S: valeur typique multipliée par 1 000
    S->>R: alerte : colonne « kilometrage »
    S->>S: remplace la colonne par sa valeur habituelle
    S->>M: dossiers nettoyés
    M-->>S: décisions, un peu moins fines
    Note over S: ces mois ne servent plus de référence
    R->>P: corrigez le fichier
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| Mesurer **un coût en euros** | Exactitude, AUC | Rater un dossier complexe coûte six fois plus qu'un expert inutile. L'exactitude ignore cette différence |
| Seuil de décision **calculé** : 150 / (150 + 900), soit 14 % | 50 % par habitude | À 14 % de risque, envoyer un expert coûte déjà moins cher en moyenne |
| **Gradient boosting** | Réseau de neurones | Très bon sur des tableaux, entraîné en une fraction de seconde, donc facile à renouveler |
| Comparer sur **un mois non vu, puis réapprendre avec lui** | Livrer le candidat testé | Sans ce réapprentissage, la version livrée a un mois de retard. Mon premier essai l'oubliait et perdait sur tous les tirages |
| Exiger **2 % de gain** | Changer dès que c'est mieux | Un petit écart peut être du hasard, et chaque version a un coût : tests, validation, risque |
| **PSI** pour la dérive | Attendre la baisse de qualité | Les réponses arrivent deux mois trop tard. Les entrées, elles, sont visibles tout de suite |
| **Neutraliser** la colonne en panne | Tout arrêter, ou corriger tout seul | Le service continue. Deviner l'unité serait risqué |
| **Dates respectées** : pas de réponse avant deux mois | Tout utiliser | Une simulation qui triche sur le calendrier donne des résultats impossibles à tenir |

## Les notions à maîtriser

- **MLOps :** les pratiques qui font vivre un modèle après sa livraison : données, versions, contrôle, remplacement.
- **Dérive des données :** les entrées changent, par exemple plus de voitures électriques.
- **Dérive du concept :** le lien entre entrées et réponse change. Un même véhicule électrique devient plus complexe à traiter. Ici, les deux arrivent ensemble.
- **PSI (indice de stabilité) :** compare deux répartitions, tranche par tranche. Zéro : rien n'a bougé. On regarde de près au-delà de 0,2, un simple repère d'usage.
- **Champion et challenger :** le modèle en service et son remplaçant possible, jugés sur les mêmes dossiers.
- **Registre de modèles :** la liste des versions, avec leurs données et leurs scores. Ici, un simple journal.
- **Fuite temporelle :** utiliser une information que l'on n'aurait pas eue à cette date.
- **LLMOps :** les mêmes idées pour un modèle de langage. On n'y réentraîne pas : on suit la consigne, la version du modèle et un jeu de test, comme au [projet 6](../p06_harness_agents/).

## Questions probables en entretien

**Votre solution coûte un peu plus cher que la solution naïve. Pourquoi la proposer ?**
Parce que l'écart est de 0,6 € sur 63 €, pour presque trois fois moins de mises en production et une panne détectée. Si le client n'a pas de contrainte de validation, le réentraînement mensuel avec un simple contrôle des entrées est un bon choix, et je le lui dirais.

**Pourquoi ne pas réentraîner tous les jours ?**
Les réponses arrivent deux mois plus tard. Réentraîner plus souvent n'apporte presque aucune information nouvelle.

**Comment savoir si une alerte est une dérive ou une panne ?**
Par la vitesse et l'ampleur. Un kilométrage typique ne triple pas en un mois. Dans le doute, un humain regarde.

**Comment le feriez-vous sur une plateforme cloud ?**
Les mêmes étapes, avec les services de la plateforme : tâche planifiée, registre de modèles, déploiement progressif, alertes. Je n'ai pas déployé celui-ci dans le cloud.

**Quelle a été la principale erreur ?**
Croire qu'une politique plus prudente serait forcément meilleure. La première version perdait contre la solution naïve sur tous les tirages. J'ai corrigé un vrai défaut, puis mesuré sur des tirages neufs, et j'ai gardé le résultat tel quel.
