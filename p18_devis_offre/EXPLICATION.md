# Comprendre le devis d'une offre, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Chiffrer une offre, c'est comme **annoncer une heure d'arrivée**. « Deux heures si tout va bien » n'est pas une promesse. Il faut connaître les bouchons habituels, et savoir si l'on roule seul ou si tout le monde passe par le même pont.

| Ce qui fait perdre de l'argent | Exemple |
|---|---|
| Additionner des estimations optimistes | Chaque lot est « probable », le total ne l'est pas |
| Traiter toutes les offres pareil | 15 % de marge pour un lot connu comme pour un lot de recherche |
| Oublier que les équipes sont partagées | Trois lots logiciels prévus en même temps |

**Ce qu'il faut réussir :** annoncer un coût et un délai que l'on tient huit fois sur dix, et pouvoir dire pourquoi.

## 2. La solution

```mermaid
flowchart TB
    P(["Projets terminés"]) --> A["<b>1. Apprendre</b><br/>dépassement par type<br/>de lot, dérive commune"]
    O(["Offre : lots,<br/>équipes, risques"]) --> S["<b>2. Simuler</b><br/>2 000 projets possibles"]
    A --> S
    S --> C["<b>3. Coût</b><br/>tenu 8 fois sur 10"]
    S --> T["<b>4. Planning</b><br/>sans dépasser<br/>les équipes"]
    T --> D["<b>Délai</b><br/>tenu 8 fois sur 10"]
    T --> R["<b>Renfort</b><br/>où une personne<br/>fait gagner du temps"]
    C --> V(["Le responsable<br/>d'offre décide"])
    D --> V
    R --> V
```

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    R["<b>Responsable d'offre</b><br/>[Personne]<br/>choisit le risque accepté"]:::personne
    E["<b>Chefs d'équipe</b><br/>[Personne]<br/>estiment les lots"]:::personne
    S["<b>Devis et plan de charge</b><br/>[Système]<br/>calcule, explique"]:::systeme
    H["<b>Historique des projets</b><br/>[Système externe]<br/>prévu et réalisé"]:::externe
    E -->|"bas, probable, haut"| S
    H -->|"dépassements"| S
    S -->|"coût, délai, équipes tendues"| R
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Devis d'offre [Conteneur]"]
        M["<b>Commandes</b><br/>__main__.py"]:::composant
        B["<b>Mesure</b><br/>mesure.py<br/>20 entreprises en parallèle"]:::composant
        D["<b>Devis</b><br/>devis.py<br/>cinq méthodes"]:::composant
        L["<b>Planning</b><br/>planning.py<br/>équipes, délais, renforts"]:::composant
        W["<b>Monde fictif</b><br/>monde.py<br/>offres et coûts réels"]:::composant
    end
    M --> B
    M --> D
    M --> L
    B --> D
    B --> L
    L --> D
    D --> W
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### Une offre, de l'estimation à l'engagement

```mermaid
sequenceDiagram
    autonumber
    actor E as Chefs d'équipe
    participant S as Programme
    actor R as Responsable d'offre
    E->>S: neuf lots, trois valeurs chacun
    S->>S: corrige avec les dépassements passés
    S->>S: simule les coûts et les plannings
    S->>R: 1,26 M€ et 81 semaines pour tenir 8 fois sur 10
    S->>R: l'équipe logiciel retient tout le projet
    R->>S: et avec une personne de plus ?
    S->>R: 12 semaines de moins
    R->>R: choisit le prix, le délai et le risque
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Aucun modèle de langage** | Demander un devis à une IA | Un prix engage l'entreprise. Il doit être recalculable à l'identique et discuté ligne par ligne |
| **Trois valeurs par lot** | Une seule | L'écart entre la basse et la haute dit ce que l'équipe ne sait pas |
| **Caler sur les projets passés** | Croire les estimations | La simulation non calée tient 56 % des prix au lieu de 80 % : les équipes sont optimistes, de bonne foi |
| Une **dérive commune** au projet | Lots indépendants | Un client qui tarde retarde tous les lots. Si on l'oublie, les écarts semblent se compenser |
| Comparer à une **marge fixe calculée** | La comparer à « pas de marge » | C'est ce que fait une entreprise sérieuse. Battre une méthode absurde ne prouve rien |
| Juger aussi **par type d'offre** | La moyenne seule | La marge fixe atteint 80 % en moyenne, mais 57 % sur les offres risquées |
| **Règle de priorité** pour le planning | Solveur d'optimisation | Assez rapide pour être rejouée des centaines de fois. Un solveur affinerait le planning final |
| **Un fichier texte** pour décrire l'offre | Un tableur | Il se relit, se compare et se contrôle à l'ouverture |

## Les notions à maîtriser

- **Lot :** un morceau de travail, avec une équipe et un début possible.
- **Chemin critique :** la suite de lots qui fixe la durée minimale, si les équipes étaient illimitées.
- **Plan de charge :** qui travaille sur quoi, semaine par semaine. Il révèle les équipes surchargées.
- **Simulation de Monte-Carlo :** rejouer le projet des milliers de fois, avec des aléas, et regarder la répartition des résultats.
- **Quantile 80 % :** la valeur que l'on ne dépasse que deux fois sur dix.
- **Corrélation :** des lots qui dérapent ensemble. Elle élargit le risque total.
- **Calage :** ajuster un modèle pour que ses « 80 % » arrivent vraiment huit fois sur dix.
- **Provision pour risques :** probabilité multipliée par impact. Utile pour plusieurs risques, trompeuse pour un seul très gros.

## Questions probables en entretien

**Si un barème suffit pour le prix, pourquoi simuler ?**
Pour le délai. Les lots se bloquent entre eux, et cela ne s'additionne pas. Si le client ne veut qu'un prix, je commence par le barème.

**Et si l'entreprise n'a pas d'historique ?**
Alors aucune méthode ne sait de combien elle se trompe. Avec dix projets, on tient déjà 75 % des prix. Je commencerais par noter le prévu et le réalisé, même dans un simple tableau.

**Pourquoi 80 %, et pas 95 % ?**
C'est un choix commercial. Plus on se protège, plus on est cher, et plus on perd d'offres. Le programme montre le prix de chaque niveau ; le responsable choisit.

**Votre simulation n'est-elle pas avantagée ?**
Oui. Le monde fictif a la forme qu'elle suppose. C'est pourquoi je regarde surtout ce qu'elle n'apporte pas : sur le prix, presque rien de plus que le barème.

**Comment le passer en vrai ?**
Relire dix à quarante projets terminés avec les chefs d'équipe, vérifier les catégories de lots, puis rejouer les dernières offres sans regarder leur issue avant la fin.
