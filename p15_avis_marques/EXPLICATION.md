# Comprendre l'arbitrage par les avis, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Demander l'avis des clients en lisant Internet, c'est comme **sonder un village en n'interrogeant que les gens du café**. Même avec une ouïe parfaite, on n'entend que le café. Il faut savoir qui parle, qui ne parle pas, et corriger.

| Défaut des avis | Exemple | Effet |
|---|---|---|
| Mauvais échantillon | Les acheteurs en ligne écrivent plus | Le magasin, majoritaire, est ignoré |
| Hors sujet | « Colis en retard », une étoile | La marque est punie pour le transporteur |
| Campagne | Cinq comptes, cent avis enthousiastes | Une mauvaise marque semble bonne |
| Hasard | Deux marques presque à égalité | On arrête la mauvaise |

**Ce qu'il faut réussir :** la bonne décision, ou l'aveu que l'on ne sait pas encore. Pas un joli tableau de bord.

## 2. La solution

```mermaid
flowchart TB
    A(["Avis"]) --> L["<b>1. Lire</b><br/>le modèle : opinion et sujet"]
    L --> H{"<b>2. Écarter</b><br/>parle du produit ?"}
    H -.->|"transport"| X["Transmis<br/>à la logistique"]
    H -->|"oui"| U["<b>3. Dédoublonner</b><br/>un avis par personne"]
    U --> P["<b>4. Repondérer</b><br/>selon les ventes<br/>de chaque canal"]
    V[("Ventes")] --> P
    P --> D{"<b>5. L'écart est-il net ?</b>"}
    D -->|"oui"| R(["Marque à revoir"])
    D -->|"non"| M(["Attendre et<br/>interroger plus"])
```

*Dans ce projet, les plaintes de transport sont seulement écartées. Les transmettre serait une suite utile.*

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Responsable de marques</b><br/>[Personne]<br/>décide"]:::personne
    S["<b>Arbitrage par les avis</b><br/>[Système]<br/>lit, corrige, mesure<br/>l'incertitude"]:::systeme
    L["<b>Modèle de langage</b><br/>[Système externe]"]:::externe
    A["<b>Avis en ligne</b><br/>[Système externe]<br/>simulés ici"]:::externe
    V["<b>Ventes par canal</b><br/>[Système externe]<br/>simulées ici"]:::externe
    S -->|"marque, ou « attendre »"| U
    A --> S
    V --> S
    S -->|"texte de l'avis"| L
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Vue C4, composants : comment le programme est-il organisé ?

*Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Arbitrage [Conteneur]"]
        M["<b>Comparaison</b><br/>__main__.py"]:::composant
        L["<b>Lecture</b><br/>lecture.py<br/>modèle ou mots-clés"]:::composant
        A["<b>Arbitrage</b><br/>arbitrage.py<br/>corriger, mesurer, décider"]:::composant
        S["<b>Marché simulé</b><br/>marche.py<br/>vérité connue, avis biaisés"]:::composant
        F[("<b>Lectures enregistrées</b><br/>lectures.json")]:::composant
    end
    M --> L
    M --> A
    M --> S
    M --> F
    A --> S
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

### De mille avis à une décision

```mermaid
sequenceDiagram
    autonumber
    participant A as Avis
    participant M as Modèle
    participant C as Code
    actor R as Responsable
    A->>M: un texte à la fois
    M-->>C: opinion, sujet
    C->>C: écarte le transport
    C->>C: garde un avis par compte
    C->>C: pondère par les ventes
    C->>C: compare les deux dernières marques
    alt Écart net
        C->>R: marque à revoir
    else Écart trop faible
        C->>R: attendre, il faut plus d'avis
    end
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Le modèle lit un avis**, le code compte | Donner mille avis et demander un résumé | Un résumé ne se vérifie pas. Un comptage, si |
| **Séparer les deux erreurs** : lecture et échantillon | Un score global | On voit que la lecture est presque parfaite et que le problème est ailleurs |
| **Marché simulé** | De vrais avis | En vrai, on ne connaît jamais la bonne réponse. Ici, on peut compter les mauvaises décisions |
| **Mille marchés** tirés au hasard | Un bel exemple | Un exemple se choisit, mille tirages non |
| **Repondérer** par les ventes | Récolter plus d'avis | Plus d'avis biaisés, c'est le même biais, avec plus d'assurance |
| **Répondre « attendre »** | Toujours désigner une marque | Une marque arrêtée à tort ne revient pas |
| **Étoiles corrigées** dans la comparaison | Comparer l'IA aux étoiles brutes | Sinon, on attribuerait à l'IA le gain de la statistique |
| **Lectures enregistrées** | Rappeler le modèle | Tout le monde peut refaire le calcul, gratuitement |

**Le bug le plus instructif du projet.** Avec les mots imposés « favorable » et « défavorable », Mistral se trompait sur presque tous les avis positifs. Son analyse était pourtant juste : « ses enfants adorent ces biscuits », puis « défavorable ». Avec « positive » et « négative », il n'a plus fait d'erreur sur ces avis. **Quand un modèle se trompe toujours dans le même sens, il faut soupçonner le format avant le modèle.** Lire une réponse brute a suffi.

## Les notions à maîtriser

- **Biais d'échantillon :** les personnes interrogées ne ressemblent pas à la population visée.
- **Repondération (post-stratification) :** donner à chaque groupe son vrai poids.
- **Erreur type :** l'incertitude due au nombre de réponses. Quatre fois plus d'avis la divisent par deux.
- **Biais et hasard :** le hasard diminue avec le nombre, le biais non.
- **Analyse de sentiment :** trouver l'opinion dans un texte. L'ironie en est le piège classique.
- **Test de décision :** ici, on désigne une marque si l'écart dépasse 1,64 fois son incertitude, soit environ 5 % de risque d'inverser les deux dernières.
- **Sortie contrainte :** le serveur interdit les mots hors liste. Le modèle est alors poussé vers un mot permis, même faux.

## Questions probables en entretien

**À quoi sert l'IA ici, si la statistique fait l'essentiel ?**
Elle sépare le produit du transport, ce que des étoiles ne peuvent pas faire : 7 points de bonnes décisions en plus. Sur ce point précis, des mots-clés suffisaient presque. C'est pour l'opinion qu'ils échouent.

**Votre version prudente dit « attendre » deux fois sur trois. Est-ce utile ?**
Oui, si l'on décide d'arrêter une marque : elle ne se trompe que dans 1 % des cas. Pour choisir où mener une enquête, la version simple suffit. Le bon seuil dépend du coût de l'erreur.

**Que feriez-vous pour réduire l'attente ?**
J'interrogerais des acheteurs en magasin. Ils sont peu nombreux dans les avis, donc ce sont eux qui créent l'incertitude.

**Un modèle plus puissant aiderait-il ?**
Non. Une lecture parfaite donne le même résultat que DeepSeek dans ma simulation.

**Vos corrections marcheraient-elles sur de vrais avis ?**
En partie. J'ai simulé les défauts que je savais corriger. En réel, je comparerais d'abord le résultat à une enquête classique sur une marque.
