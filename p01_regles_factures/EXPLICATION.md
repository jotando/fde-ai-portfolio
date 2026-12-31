# Comprendre le contrôle des factures, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Avant de payer, un comptable pose trois questions : l'a-t-on commandé ? L'a-t-on reçu ? Le prix est-il le bon ? C'est le **rapprochement à trois** : commande, réception, facture. Ce projet le fait pour lui et ne lui laisse que les factures douteuses, avec la raison écrite en clair.

| Risque | Conséquence |
|---|---|
| Payer deux fois la même facture | Argent difficile à récupérer |
| Un IBAN changé par un fraudeur | Argent perdu |
| Payer ce qui n'est pas livré | Plus de levier sur le fournisseur |
| Bloquer une bonne facture | Fournisseur fâché, pénalités de retard |

**Ce qu'il faut réussir :** laisser passer seules les factures justes, arrêter les autres, et pouvoir tout expliquer à un auditeur.

## 2. La solution

```mermaid
flowchart TB
    F(["Facture"]) --> A["<b>1. Identité</b><br/>doublon, fournisseur, IBAN"]
    A --> B["<b>2. Calculs</b><br/>montant HT, TVA"]
    B --> C["<b>3. Commande</b><br/>existe ? bon fournisseur ?<br/>bon prix ?"]
    C --> D["<b>4. Réception</b><br/>quantités cumulées"]
    D --> E{"Motifs trouvés"}
    E -->|"aucun"| P(["PAYER"])
    E -->|"écart en notre faveur"| V(["VÉRIFIER"])
    E -->|"au moins un grave"| X(["BLOQUER"])
```

Une facture passe **tous** les contrôles, même après un premier motif : le comptable voit tout d'un coup.

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Comptable</b><br/>[Personne]<br/>traite les factures bloquées"]:::personne
    S["<b>Contrôle des factures</b><br/>[Système]<br/>dix règles, une décision,<br/>des motifs"]:::systeme
    R["<b>Référentiels</b><br/>[Système externe]<br/>fournisseurs, commandes,<br/>réceptions"]:::externe
    F["<b>Factures reçues</b><br/>[Système externe]"]:::externe
    F --> S
    S -->|"lit"| R
    S -->|"décision + motifs"| U
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Le cas d'une fraude suivie de la vraie facture

```mermaid
sequenceDiagram
    autonumber
    participant X as Fraudeur
    participant F as Fournisseur
    participant S as Contrôle
    actor C as Comptable
    X->>S: facture imitée, autre IBAN
    S->>C: BLOQUER, IBAN modifié
    Note over S: la quantité reçue n'est pas consommée
    F->>S: vraie facture
    S->>S: quantité encore disponible
    S->>C: PAYER
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Des règles** | Un modèle statistique | Le critère est connu et doit être justifié. Un modèle ajouterait du doute là où il n'y en a pas |
| Montants en **`Decimal`** | `float` | En `float`, 0,1 + 0,2 ne donne pas exactement 0,3. En comptabilité, un centime d'écart est une erreur |
| **Fonction pure** : des listes en entrée, des résultats en sortie | Lire la base dans les règles | Se teste sans base de données, et se réutilise. Le [projet 5](../p05_agent_litiges/) l'appelle tel quel |
| Un **motif codé + une phrase** | Un simple oui ou non | Le code sert aux programmes, la phrase sert au comptable |
| Numéro de facture **normalisé** | Comparaison exacte | « FA-2026-001 » et « fa 2026 001 » sont la même facture |
| Une facture bloquée **ne consomme pas** la quantité reçue | Tout cumuler | Sinon, une fraude ferait bloquer la vraie facture |
| Objets **figés** (`frozen=True`) | Objets modifiables | Une règle ne peut pas changer une donnée pour la suivante |
| **Tolérances** en haut du fichier | Valeurs dans le code | Le métier les voit et les fait changer sans chercher |

**La structure de données qui compte.** Les commandes sont rangées dans un dictionnaire, par numéro. Trouver une commande est donc immédiat, qu'il y en ait cent ou un million.

## Les notions à maîtriser

- **Rapprochement à trois :** commande, réception, facture.
- **Fausse alerte et oubli :** bloquer à tort, ou laisser passer. On règle les tolérances entre les deux.
- **Règle déterministe :** même entrée, même sortie, toujours.
- **Donnée synthétique :** ici, les anomalies sont fabriquées à partir des mêmes définitions que les règles. Le score parfait prouve que le code est correct, rien de plus.

## Questions probables en entretien

**Pourquoi présenter un projet sans IA ?**
Parce que savoir ne pas en mettre fait partie du métier. Ici, des règles traitent 79 % des factures seules, sans coût par facture et avec une justification.

**Quand passeriez-vous à un modèle ?**
Pour ce que les règles ne savent pas écrire : une fraude inhabituelle, ou un litige dont la réponse est dans des messages. Et en complément des règles, pas à leur place.

**Que feriez-vous avec de vraies données ?**
Je rejouerais une année de factures déjà traitées, puis je comparerais avec les décisions des comptables. Les écarts montrent soit une règle à corriger, soit une erreur passée.
