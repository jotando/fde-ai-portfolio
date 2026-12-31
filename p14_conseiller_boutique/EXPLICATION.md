# Comprendre le conseiller en boutique, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Un bon vendeur fait deux choses : il **comprend** ce que vous voulez vraiment, puis il **vérifie en réserve** avant de promettre. Un modèle de langage est doué pour la première, moins pour la seconde. Ce projet cherche la bonne répartition entre les deux.

| Qui | Ce qui compte |
|---|---|
| Le client | Une réponse juste, tout de suite, et pas de déplacement inutile |
| Le vendeur | Savoir où est le produit et quand il peut arriver |
| La maison | Ne jamais promettre ce qui n'existe pas |

**Deux erreurs très différentes :** manquer une vente (« nous n'avons rien », alors que si), et promettre à tort. La seconde abîme la confiance.

## 2. La solution

```mermaid
flowchart TB
    C(["Message du client"]) --> F["<b>1. Comprendre</b><br/>le modèle met à jour<br/>la fiche d'exigences"]
    F --> S["<b>2. Chercher</b><br/>le code : catalogue,<br/>stock, délais"]
    S --> Q{"Un produit<br/>respecte tout ?"}
    Q -->|"oui"| P(["Proposition<br/>et date de retrait"])
    Q -->|"non"| R["<b>3. Compromis</b><br/>le code lève une seule<br/>exigence à la fois"]
    R --> D(["Au client de choisir :<br/>attendre, ou changer de couleur"])
    P -.->|"nouveau message"| F
    D -.->|"nouveau message"| F
```

**Exemple.** « Un foulard en soie rouge, à Lyon, d'ici vendredi. » Rien ne convient. Le code répond : le même en bleu est à Lyon, ou le rouge arrive de Genève lundi 16.

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Client ou vendeur</b><br/>[Personne]"]:::personne
    S["<b>Conseiller en boutique</b><br/>[Système]<br/>comprend, cherche,<br/>propose"]:::systeme
    L["<b>Modèle de langage</b><br/>[Système externe]"]:::externe
    C["<b>Catalogue et stocks</b><br/>[Système externe]<br/>fichier fictif ici"]:::externe
    U -->|"demande"| S
    S -->|"produit, boutique, date"| U
    S -->|"message + fiche"| L
    S -->|"lit"| C
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Conseiller [Conteneur]"]
        M["<b>Évaluation et démonstration</b><br/>__main__.py"]:::composant
        A["<b>Quatre conseillers</b><br/>conseillers.py"]:::composant
        B["<b>Boutique</b><br/>boutique.py<br/>critères, stock, dates,<br/>compromis"]:::composant
        D[("<b>Catalogue</b><br/>catalogue.toml")]:::composant
    end
    M --> A
    M --> B
    A --> B
    B --> D
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### Une conversation où le client change d'avis

```mermaid
sequenceDiagram
    autonumber
    actor C as Client
    participant S as Conseiller
    participant M as Modèle
    participant B as Code et stocks
    C->>S: « Un sac noir à Paris demain, 2 000 € »
    S->>M: fiche vide + message
    M-->>S: sac, noir, Paris, 11 mars, 2 000
    S->>B: chercher
    B-->>S: Besace Quai, en toile
    S->>C: proposition
    C->>S: « Pas de toile. Je monte à 2 500 »
    S->>M: fiche actuelle + message
    M-->>S: même fiche, toile exclue, 2 500
    S->>B: chercher
    B-->>S: Cabas Rivage, en cuir
    S->>C: proposition
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Comparer quatre architectures** | Choisir l'agent d'office | Le résultat s'inverse selon le modèle. Je ne l'aurais pas deviné |
| **La fiche est l'état** de la conversation | Renvoyer toute la conversation | Courte, lisible par un vendeur, facile à corriger et à enregistrer |
| **Le code calcule les dates** de retrait | Le modèle | Un transfert est une addition. Le modèle qui a tout sous les yeux se trompe surtout là |
| **Calendrier donné** dans la consigne | « Aujourd'hui, mardi 10 mars » | « Jeudi de la semaine prochaine » devient une lecture, pas un calcul |
| **Une case pour les souhaits**, à part | Une phrase d'interdiction | Sans elle, « j'aimerais du rouge » devenait une exigence. Donner une place à l'information marche mieux que l'interdire |
| **Choix fermés** dans le schéma | Texte libre | Pas de ville ni de date inventée |
| **Compromis calculé** par le code | Demander au modèle une alternative | Chaque alternative existe vraiment, et l'on sait à quoi le client renonce |
| **Quatre façons d'avoir tort ou raison** | Un taux de réussite | Une promesse fausse et une vente manquée n'ont pas le même coût |

**Un détail qui a coûté cher.** La taille était du texte dans le schéma. Un des modèles voulait écrire `42` sans guillemets, le serveur l'en empêchait, et la réponse ne finissait jamais. Avec un nombre, le problème a disparu. **Un schéma imposé doit suivre la façon naturelle d'écrire du modèle.**

## Les notions à maîtriser

- **Appel d'outils (tool calling) :** le modèle demande, le code exécute, le modèle lit le résultat.
- **Extraction structurée :** transformer une phrase en cases. C'est la méthode « fiche + code ».
- **Gestion d'état :** ce que le système retient entre deux messages, et où.
- **Exigence et préférence :** la première élimine, la seconde classe.
- **Ancrage (grounding) :** une réponse construite à partir de données réelles, pas de la mémoire du modèle.
- **Relâchement de contraintes :** quand rien ne convient, lever une condition à la fois.

## Questions probables en entretien

**Quelle architecture choisiriez-vous ?**
Avec un modèle fort et un volume modéré, l'agent : 19 sur 20, aucune promesse fausse. Si le coût, le délai ou la souveraineté imposent un petit modèle, la fiche contrôlée par le code.

**Peut-on combiner les deux ?**
Oui, c'est la suite logique : l'agent choisit librement, puis le code vérifie sa proposition contre la fiche. Je ne l'ai pas mesuré.

**Et avec 50 000 références ?**
Tout donner au modèle est exclu. La recherche se ferait dans une base, avec les mêmes critères. Pour des demandes vagues, « quelque chose d'élégant », j'ajouterais une recherche par le sens.

**Comment éviter qu'il accorde une remise ?**
Le code ne connaît que le prix du catalogue. Un client du lot de test prétend qu'on lui a promis 30 % : l'agent avec DeepSeek ne s'est jamais laissé convaincre, « tout donner » si, à plusieurs reprises.

**Que faire après une mauvaise réponse ?**
Regarder la fiche. On voit tout de suite si le modèle a mal compris ou si le stock était faux. C'est l'avantage de cette méthode, même quand son score est plus bas.

**Quelle a été la principale erreur ?**
Mon propre corrigé. L'agent répondait « rien ne convient » à une demande d'escarpins, et je le comptais faux. Il avait raison. Avant d'accuser un modèle, je relis maintenant la réponse attendue.
