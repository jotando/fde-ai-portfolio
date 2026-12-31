# Comprendre le choix des prospects, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Une équipe commerciale ressemble à **un pêcheur qui n'a que 150 lancers**. Pêcher au hasard rapporte peu. Regarder où l'on a déjà pris du poisson rapporte beaucoup plus. Le modèle fait cela : il apprend des signatures passées où lancer ensuite.

**La question métier n'est pas** « ce prospect va-t-il signer ? », mais « **lesquels appeler en premier**, puisqu'on ne peut pas tous les appeler ? ». Cette différence décide de toute la suite.

**Ce qu'il faut réussir :** plus de signatures avec le même nombre d'appels, et faire mieux que le tri habituel par chiffre d'affaires.

## 2. La solution

```mermaid
flowchart TB
    H[("Historique<br/>des contacts")] --> D["<b>1. Couper dans le temps</b><br/>le passé pour apprendre,<br/>la suite pour juger"]
    D --> A["<b>2. Apprendre</b><br/>régression logistique<br/>et gradient boosting"]
    D --> R["<b>Référence</b><br/>tri par chiffre d'affaires,<br/>par visites"]
    A --> S["<b>3. Donner un score</b><br/>à chaque prospect"]
    S --> T["<b>4. Garder les 150 premiers</b>"]
    R --> T
    T --> M{"<b>5. Compter</b><br/>les signatures"}
    M --> L(["Liste d'appels"])
```

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Commercial</b><br/>[Personne]<br/>appelle, note le résultat"]:::personne
    S["<b>Priorité des appels</b><br/>[Système]<br/>classe les prospects"]:::systeme
    C["<b>Outil commercial</b><br/>[Système externe]<br/>données simulées ici"]:::externe
    S -->|"liste de 150 noms"| U
    C -->|"historique, prospects"| S
    U -->|"signé ou non"| C
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### De l'historique à la liste d'appels

```mermaid
sequenceDiagram
    autonumber
    participant C as Historique
    participant S as Programme
    participant M as Modèle
    actor V as Commercial
    C->>S: 6 000 contacts datés
    S->>S: 75 % les plus anciens / 25 % suivants
    S->>M: apprend sur le passé seulement
    S->>M: 1 500 prospects suivants
    M-->>S: une probabilité pour chacun
    S->>S: compte les signatures parmi les 150 premiers
    S->>V: liste triée
    V->>C: résultat des appels
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Couper dans le temps** | Tirer au hasard | En réel, on prédit l'avenir avec le passé. Un tirage au hasard laisserait le modèle « voir » le futur |
| Compter les **signatures pour 150 appels** | Exactitude | Si 1 prospect sur 10 signe, dire toujours « non » donne 90 % d'exactitude et zéro vente |
| Garder aussi **l'AUC** | Une seule mesure | L'AUC juge tout le classement, les signatures jugent le haut de la liste, le seul qui serve |
| Commencer par une **régression logistique** | Directement le plus puissant | Simple, rapide, explicable. Elle apporte déjà l'essentiel : de 29 à 55 signatures |
| Ajouter le **gradient boosting** | S'arrêter là | Il voit les effets croisés, comme « panier moyen élevé *et* plateforme compatible », et gagne environ 6 signatures |
| Pas de réseau de neurones | Deep learning | Sur un tableau de quelques milliers de lignes, les arbres sont en général aussi bons et bien plus simples |
| **Pipeline** scikit-learn | Préparer les données à part | Médianes et échelles sont calculées sur le passé seulement. Sinon, l'information du test fuit dans l'apprentissage |
| **Huit tirages** | Un seul | Le premier tirage donnait 50 aux deux modèles. J'aurais conclu à tort que le boosting ne servait à rien |

## Les notions à maîtriser

- **Régression logistique :** additionne des points pour et contre, puis convertit le total en probabilité.
- **Gradient boosting :** une suite de petits arbres de décision, où chacun corrige les erreurs des précédents.
- **AUC :** probabilité que le modèle classe un signataire devant un non-signataire. 0,5 vaut le hasard, 1 la perfection.
- **Score de Brier :** les probabilités annoncées sont-elles justes ? Utile si l'on calcule un gain attendu.
- **Surapprentissage :** apprendre par cœur au lieu de comprendre. On le voit quand le score chute sur des données nouvelles.
- **Fuite de données :** une information du futur qui se glisse dans l'apprentissage. Le score est alors trop beau pour être vrai.
- **Biais de sélection :** on ne connaît le résultat que des prospects appelés. Si l'on n'appelle que les favoris du modèle, il n'apprend plus rien des autres.

## Questions probables en entretien

**Comment prouver le gain sur le terrain ?**
Par un essai comparé : une partie des appels suit le modèle, une autre la méthode habituelle, tirée au sort. On compare les signatures.

**Que dites-vous à un commercial qui ne croit pas au score ?**
Je lui montre ce qui pèse dans le classement, et je lui laisse une part d'appels libres. Son avis est aussi une donnée utile.

**Le boosting vaut-il sa complexité ?**
Six signatures de plus en moyenne, mais presque rien sur 2 tirages sur 8. Si l'équipe n'a personne pour l'entretenir, je garderais la régression.

**Est-ce soumis aux règles sur le score de crédit ?**
Ici, on classe des entreprises à démarcher, pas des particuliers à qui prêter. Si l'usage changeait, il faudrait refaire l'analyse avec un juriste.
