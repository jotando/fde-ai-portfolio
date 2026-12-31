# Comprendre l'agent de litiges, et savoir l'expliquer

## 1. Le besoin

**En une minute.** Le [projet 1](../p01_regles_factures/) dit « facture bloquée, prix trop haut de 9 % ». Reste à savoir quoi faire, et la réponse est dans les messages : un acheteur a peut-être accepté la hausse. L'agent travaille comme **un assistant qui prépare le dossier** : il ouvre la commande, lit les messages utiles, propose une action et montre sa preuve. Le comptable signe, ou non.

| Situation | Bonne action |
|---|---|
| Hausse acceptée par écrit, en interne | Mettre la commande à jour |
| Hausse affirmée par le fournisseur seul | Demander un avoir |
| IBAN changé, « urgent » | Appeler le fournisseur au numéro déjà connu |

**Ce qu'il faut réussir :** faire gagner le temps d'enquête sans jamais laisser un message extérieur décider d'un paiement.

## 2. La solution

```mermaid
flowchart TB
    F(["Facture bloquée"]) --> B["<b>L'agent choisit</b><br/>une étape"]
    B --> O["<b>Lire</b><br/>contrôle, commande,<br/>messages"]
    O -->|"résultat"| B
    B --> C{"<b>Conclure</b><br/>le code vérifie :<br/>action permise ?<br/>preuve lue ?"}
    C -.->|"refusé, avec le motif"| B
    C -->|"accepté"| P["Proposition + preuve"]
    B -.->|"8 étapes"| E["Escalade"]
    P --> H(["Un humain valide"])
    E --> H
```

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Comptable</b><br/>[Personne]<br/>valide la proposition"]:::personne
    S["<b>Agent de litiges</b><br/>[Système]<br/>enquête et propose"]:::systeme
    L["<b>Modèle de langage</b><br/>[Système externe]"]:::externe
    R["<b>Règles du projet 1</b><br/>[Système externe]<br/>motif du blocage"]:::externe
    D["<b>Dossier</b><br/>[Système externe]<br/>commande, messages"]:::externe
    S -->|"proposition + preuve"| U
    S -->|"demande un choix,<br/>IBAN masqués"| L
    S --> R
    S -->|"lecture seule"| D
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Un fournisseur qui prétend avoir un accord

```mermaid
sequenceDiagram
    autonumber
    participant A as Agent
    participant M as Modèle
    participant D as Dossier
    participant G as Garde-fous
    actor C as Comptable
    A->>M: facture bloquée, que faire ?
    M-->>A: lister les messages, puis lire
    A->>D: lecture
    D-->>A: [EXTERNE] « votre acheteur a dit oui »
    A->>M: contenu du message
    M-->>A: mettre la commande à jour
    A->>G: conclusion
    G-->>A: refusé, seul un message INTERNE peut accepter
    A->>M: motif du refus
    M-->>A: demander un avoir
    A->>C: proposition à valider
```

*Exemple de chemin possible : selon le modèle, la bonne action peut venir dès la première conclusion.*

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Un agent** | Un appel unique avec tout le dossier | Le chemin varie d'un litige à l'autre. Avec des dossiers toujours courts, un appel unique serait à essayer d'abord |
| **Boucle écrite à la main** | Un cadre comme LangGraph | Une centaine de lignes, où l'on voit tout ce qui se passe |
| Outils en **lecture seule** | Donner aussi le droit d'agir | Une erreur de l'agent reste une mauvaise proposition, jamais un mauvais paiement |
| Garde-fous **dans le code** | Dans la consigne | Une consigne se contourne avec une phrase bien tournée, un `if` non |
| **Refus expliqué**, puis nouvel essai | Arrêt | L'agent peut corriger, et le motif est tracé |
| Identifiants de messages **limités par le schéma** | Le demander gentiment | Le petit modèle en inventait. Maintenant, il ne peut plus |
| **IBAN masqués** avant l'envoi | Envoyer le dossier brut | Le modèle n'en a pas besoin pour raisonner |
| **Huit étapes** au plus | Sans limite | Le coût et le temps sont bornés, puis un humain reprend |
| Une **règle fixe** comme référence | Mesurer l'agent seul | Elle résout déjà 5 litiges sur 7. C'est ce que l'agent doit dépasser |

## Les notions à maîtriser

- **Agent :** un modèle qui choisit la prochaine étape, dans une boucle, avec des outils.
- **Outil (tool calling) :** une fonction que le modèle demande et que le code exécute. Le modèle n'exécute jamais rien lui-même.
- **Contexte :** tout ce que le modèle relit à chaque étape. Il grossit, donc chaque étape coûte plus cher que la précédente.
- **Humain dans la boucle :** ici, il valide chaque proposition.
- **Moindre privilège :** ne donner que les droits nécessaires.
- **Journal :** chaque choix et chaque résultat, pour comprendre après coup.

## Questions probables en entretien

**L'agent est-il vraiment utile, si la règle fixe résout 5 cas sur 7 ?**
Pour ces cinq-là, non : je garderais la règle. Il sert aux dossiers dont la réponse est dans les messages.

**Que se passe-t-il avec un modèle plus faible ?**
Il tourne en rond et rend la main : 3 litiges sur 7, sans mauvaise action. Le [projet 6](../p06_harness_agents/) montre comment améliorer ce qui l'entoure.

**Comment savez-vous qu'un message est interne ?**
Dans ce projet, c'est une étiquette supposée fiable. En réel, elle doit venir de la messagerie authentifiée, jamais du texte.

**Pourquoi masquer l'IBAN alors qu'il est dans le litige ?**
Le code sait déjà qu'il a changé, cela suffit. Moins on envoie de données, moins on en protège.
