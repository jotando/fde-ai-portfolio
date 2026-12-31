# Comprendre l'évaluation d'agents, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Pour savoir si un correcteur d'examen est bon, on lui donne **des copies dont on connaît déjà la note**. S'il met 18 à une copie truffée d'erreurs, on ne lui confie pas l'examen. Ce projet fait passer cet examen à des juges automatiques, avant de leur confier le travail d'autres agents.

| Qui | Sa question |
|---|---|
| L'analyste crédit | Puis-je relire seulement les notes douteuses ? |
| Le responsable des risques | Combien de mauvaises notes passent ? |
| L'équipe IA | Ma nouvelle consigne est-elle meilleure que l'ancienne ? |

**Ce qu'il faut réussir :** un juge dont on connaît les deux erreurs possibles, laisser passer un défaut et refuser une bonne note.

## 2. La solution

```mermaid
flowchart TB
    subgraph E["Étape A : examiner le juge"]
        D(["Dossiers fictifs"]) --> N["Notes correctes,<br/>et notes à défaut connu"]
        N --> J["Quatre juges"]
        J --> M(["Défauts vus,<br/>refus à tort"])
    end
    subgraph P["Étape B : le mettre au travail"]
        R["<b>Rédacteur</b>"] --> L{"<b>Relecteur</b><br/>code, puis modèle"}
        L -.->|"reproches précis"| R
        L -->|"rien à redire"| V(["Analyste valide"])
        L -->|"3 essais"| H(["Analyste reprend"])
        S["Modèle de secours"] -.->|"si panne"| R
    end
    M -->|"on choisit le juge"| L
```

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    A["<b>Analyste</b><br/>[Personne]<br/>valide ou reprend"]:::personne
    E["<b>Équipe IA</b><br/>[Personne]<br/>choisit le juge"]:::personne
    S["<b>Notes de crédit<br/>et leur contrôle</b><br/>[Système]"]:::systeme
    M1["<b>Modèle principal</b><br/>[Système externe]"]:::externe
    M2["<b>Modèle de secours</b><br/>[Système externe]"]:::externe
    S -->|"note + reproches"| A
    S -->|"scores des juges"| E
    S --> M1
    S -.->|"en cas de panne"| M2
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Évaluation d'agents [Conteneur]"]
        M["<b>Mesures</b><br/>__main__.py"]:::composant
        A["<b>Agents</b><br/>agents.py<br/>rédacteur, relecteur, état"]:::composant
        J["<b>Juges</b><br/>juges.py<br/>code, note, grille, mixte"]:::composant
        D["<b>Dossiers</b><br/>dossiers.py<br/>politique, notes étiquetées"]:::composant
    end
    M --> A
    M --> J
    M --> D
    A --> J
    J --> D
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### Ce qui se passe pour une note

```mermaid
sequenceDiagram
    autonumber
    participant R as Rédacteur
    participant C as Contrôle par le code
    participant L as Lecture par le modèle
    participant E as État
    actor A as Analyste
    loop Trois fois au plus
        R->>E: note et avis
        E->>C: nombres, calculs, avis
        alt Le code trouve un défaut
            C-->>E: reproche précis, sans appel au modèle
        else Rien trouvé
            C->>L: risque oublié ? fait inventé ?
            L-->>E: reproches, ou rien
        end
        E-->>R: reproches à corriger
    end
    E->>A: note à valider, ou à reprendre avec ses reproches
```

*La boucle s'arrête dès que le relecteur n'a plus de reproche.*

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Défauts injectés** | Faire annoter 100 notes par des experts | On connaît la vérité sans attendre. Les experts restent nécessaires ensuite, sur de vraies notes |
| Compter **deux erreurs** à part | Un seul score | Un juge qui refuse tout voit 100 % des défauts, et ne sert à rien |
| **Questions fermées**, une par défaut | Une note sur 5 | Une note mélange tout. Une question donne un reproche que l'on peut corriger |
| Le modèle **écrit son examen avant** de trancher | Répondre d'abord | S'il répond d'abord, il justifie ensuite sa réponse |
| **Le code pour les calculs** | Tout demander au modèle | Une division est exacte, gratuite et immédiate en code |
| **Réponse illisible = refus** | L'ignorer | Le silence d'un juge n'est pas un accord |
| **État explicite** (`Etat`) | Une conversation qui s'allonge | On voit chaque version et chaque reproche, et on pourrait reprendre après un arrêt |
| **Trois tours** au plus | Jusqu'à l'accord | Deux modèles peuvent se renvoyer la balle sans fin, ou finir par se mettre d'accord sur une erreur |
| **Contrôle final séparé** | Utiliser le verdict du relecteur | Sinon, l'équipe se note elle-même |
| Notes correctes **longues et maladroites** | Seulement de belles notes | Vérifie que le juge ne punit pas le style |

## Les notions à maîtriser

- **LLM-as-judge :** un modèle qui évalue la sortie d'un autre.
- **Calibrer un juge :** comparer ses verdicts à une vérité connue, avant de s'en servir.
- **Biais du juge :** préférence pour les textes longs, bien écrits ou qui lui ressemblent.
- **Multi-agents :** plusieurs rôles, chacun avec sa consigne. Utile si les rôles se contrôlent, coûteux s'ils se répètent.
- **Secours (fallback) :** un autre modèle, prêt à prendre le relais. Il doit avoir été évalué lui aussi.
- **Évaluation continue :** rejouer le même examen à chaque changement de consigne ou de modèle.
- **Observabilité :** pouvoir retrouver, pour une note donnée, chaque version et chaque reproche.

## Questions probables en entretien

**Quel juge mettriez-vous en production ?**
Avec DeepSeek, le code d'abord, puis la grille complète. En recombinant les réponses déjà enregistrées, cela donne 87 défauts sur 87, avec 0 ou 1 refus à tort sur 45. Mais j'ai trouvé cette combinaison après avoir vu les résultats : il faudrait la confirmer sur de nouvelles notes.

**Vous pensiez que le juge mixte gagnerait. Pourquoi a-t-il perdu ?**
Je le sais seulement en partie. Il oublie plus de risques alors que la question est la même. Mon hypothèse : en vérifiant aussi l'avis, la grille complète oblige le modèle à chercher les risques une seconde fois. Je ne l'ai pas testée.

**Faut-il toujours plusieurs agents ?**
Non. Avec DeepSeek, le rédacteur seul fait 15 sur 15 : le relecteur ne sert que d'assurance. Je commence par un agent et j'en ajoute un si la mesure le justifie.

**Le même modèle peut-il écrire et relire ?**
Ici, oui, parce que le code fait une grande partie du contrôle. Pour ce qui demande de lire, je préférerais un autre modèle : deux copies du même ont souvent les mêmes angles morts.

**Et les vrais analystes ?**
Ils sont la référence. La suite serait de leur faire juger une cinquantaine de vraies notes, puis de comparer avec le juge.
