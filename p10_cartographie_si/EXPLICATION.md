# Comprendre la cartographie du SI, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Une carte du système d'information ressemble à **un plan de réseau de métro**. Elle dit quelles applications existent et quels échanges les relient. Quand une ligne ferme, on voit qui est touché. Mais un plan qui n'est pas mis à jour est pire que pas de plan : on s'y fie, et il ment.

| Qui | Sa question | Aujourd'hui |
|---|---|---|
| Un directeur métier | Que se passe-t-il si on change l'outil d'horaires ? | Une semaine d'enquête |
| L'architecte | Ma carte est-elle à jour ? | Il ne sait pas |
| Le comité d'architecture | Quels sont les points à corriger d'abord ? | Des avis, peu de faits |

**Ce qu'il faut réussir :** répondre tout de suite à une question d'impact, mesurer la qualité de la carte, et la tenir à jour sans relire tous les comptes rendus.

## 2. La solution

```mermaid
flowchart TB
    D(["Compte rendu de projet"]) --> L["<b>1. Lire</b><br/>le modèle relève les échanges<br/>décidés ou réalisés"]
    L --> C["<b>2. Contrôler</b><br/>citation présente ?<br/>cohérent avec la carte ?"]
    C -->|"oui"| H{"<b>3. Valider</b><br/>le responsable"}
    C -.->|"non"| R["Rejet avec son motif"]
    H -->|"accepte"| M[("Carte du SI")]
    M --> I["<b>4. Mesurer</b><br/>complétude, fraîcheur"]
    M --> E["<b>5. Contrôler</b><br/>principes d'urbanisation"]
    M --> A["<b>6. Simuler</b><br/>impact d'un arrêt"]
    I --> K(["Dossier du comité d'architecture"])
    E --> K
    A --> K
```

**Exemple d'impact.** Si l'outil d'horaires s'arrête, la comptabilité est touchée. Personne n'y pense, mais le chemin l'explique : horaires → roulement des conducteurs → paie → comptabilité.

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    A["<b>Architecte</b><br/>[Personne]<br/>prépare le comité"]:::personne
    R["<b>Responsable d'application</b><br/>[Personne]<br/>valide les mises à jour"]:::personne
    S["<b>Cartographie vivante</b><br/>[Système]<br/>mesure, contrôle,<br/>simule, propose"]:::systeme
    L["<b>Modèle de langage</b><br/>[Système externe]<br/>local ou hébergé"]:::externe
    P["<b>Comptes rendus de projet</b><br/>[Système externe]"]:::externe
    A -->|"interroge"| S
    R -->|"valide"| S
    S -->|"lit"| P
    S -->|"texte + liste<br/>des applications"| L
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Cartographie [Conteneur]"]
        E["<b>Commandes</b><br/>__main__.py<br/>et évaluation"]:::composant
        L["<b>Lecture</b><br/>lecture.py<br/>proposer, contrôler,<br/>appliquer"]:::composant
        C["<b>Carte</b><br/>carte.py<br/>indicateurs, écarts,<br/>impact, vue"]:::composant
        D[("<b>Données</b><br/>carte.toml")]:::composant
    end
    E --> L
    E --> C
    L --> C
    C --> D
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### Ce qui se passe pour un compte rendu

```mermaid
sequenceDiagram
    autonumber
    participant P as Compte rendu
    participant S as Cartographie
    participant M as Modèle
    actor R as Responsable
    S->>P: lit le texte
    S->>M: texte + codes des applications
    M-->>S: échanges changés, avec citation
    S->>S: la citation est-elle dans le texte ?
    S->>S: l'échange existe-t-il déjà ? est-il inconnu ?
    alt Proposition cohérente
        S->>R: proposition + phrase
        R-->>S: accepte ou refuse
        S->>S: nouvelle version de la carte
    else Incohérente
        S->>S: rejet avec son motif
    end
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| Carte en **fichier TOML versionné** | Outil du marché, base de données | Lisible par tous, relue comme du code, historique gratuit avec git. À 500 applications, je prendrais un outil dédié |
| **Parcours de graphe en largeur** pour l'impact | Demander au modèle | La réponse est exacte, instantanée et donne le chemin le plus court. Un modèle pourrait oublier une branche |
| Le modèle ne sert **qu'à lire** les textes | Règles sur mots-clés | « Refusé », « à l'étude », « ne pousse plus rien » : les tournures sont trop variées. La méthode par mots-clés trouve 1 changement sur 10 |
| Codes d'application **imposés par le schéma** | Texte libre | Le modèle ne peut pas inventer une application. `HORS_CARTE` lui laisse une sortie honnête |
| **Contrôle contre la carte** | Faire confiance | On ne supprime pas un échange qui n'existe pas |
| `appliquer` rend une **nouvelle carte** | Modifier la carte sur place | On peut comparer avant et après, et revenir en arrière |

**Le cœur technique en trois idées**

1. *Un graphe orienté.* Les applications sont les points, les échanges les flèches. « Qui est touché ? » devient « quels points puis-je atteindre ? ».
2. *Une mémoire des points déjà vus.* Sans elle, une boucle entre deux applications ferait tourner le calcul sans fin. Un test le vérifie.
3. *Des règles d'urbanisation écrites en code.* « Pas d'accès direct à une base » n'est plus un principe dans un document : c'est une liste d'écarts.

## Les notions à maîtriser

- **Urbanisation du SI :** organiser les applications comme une ville, en quartiers, avec des voies communes, pour pouvoir changer un bâtiment sans casser la rue.
- **Processus, application, donnée, infrastructure :** les quatre couches classiques d'une cartographie. Ce projet couvre les trois premières.
- **TOGAF :** une méthode d'architecture d'entreprise, par étapes : vision, existant, cible, écarts, trajectoire.
- **ArchiMate :** un langage graphique normalisé pour dessiner ces couches et leurs liens.
- **C4 :** une autre façon de dessiner, par zooms, plutôt pour un système que pour toute l'entreprise.
- **Donnée de référence, ou maître :** l'application qui fait foi. Deux maîtres pour une donnée, et les écarts commencent.
- **Socle d'échange :** passage commun entre applications (API, événements), au lieu de liens directs deux à deux.

## Questions probables en entretien

**Comment convaincre les équipes de tenir la carte à jour ?**
En leur demandant peu : valider une proposition déjà rédigée prend une minute. Et en affichant la fraîcheur par direction, qui se voit en comité.

**Pourquoi ne pas laisser l'IA mettre la carte à jour seule ?**
Parce qu'un des deux modèles testés a obéi à une instruction cachée dans un compte rendu. Une carte fausse fait prendre de mauvaises décisions, et longtemps après.

**Par quel écart commenceriez-vous ?**
Par les accès directs à une base qui touchent une application vitale : une mise à jour peut arrêter l'exploitation sans prévenir. Ensuite, les deux maîtres pour les abonnements, car le client voit l'erreur.

**Avez-vous pratiqué TOGAF ou ArchiMate sur ce projet ?**
Non. J'applique leurs idées : existant, écarts, principes, vues par public. Je n'ai pas produit de modèle ArchiMate ici.

**Que faudrait-il pour un vrai SI ?**
Relier la carte aux traces réelles des échanges. La carte dit ce qui est déclaré, les traces disent ce qui se passe : l'écart entre les deux est le plus intéressant.
