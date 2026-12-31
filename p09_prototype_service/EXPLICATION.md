# Comprendre le passage du prototype au service, et savoir l'expliquer

## En une minute, pour un non-technicien

Un prototype est comme **un bon plat cuisiné chez soi**. Un service est **un restaurant**. La recette est la même, mais il faut aussi contrôler qui entre, servir quand un cuisinier est malade, changer la carte sans fermer, et savoir ce qui s'est passé hier soir.

La recette vient du [projet 8](../p08_rag_securise/) : un assistant qui répond aux techniciens à partir des notices. Ce projet n'y touche pas. Il construit le restaurant autour, puis provoque des incidents pour vérifier qu'il tient.

## Le besoin

L'assistant du projet 8 répond juste, mais sur un poste, lancé à la main. Pour le confier à des techniciens, il faut savoir qui l'appelle, tenir pendant les pannes, livrer une correction en journée, et revenir en arrière si elle est mauvaise. **Ce qu'il faut réussir :** que l'utilisateur ne voie pas les incidents, ou reçoive au moins un message clair.

## Vue d'ensemble

```mermaid
flowchart TB
    Q(["Question + clé d'accès"]) --> A{"<b>1. Qui est-ce ?</b><br/>clé connue ?"}
    A -->|"non"| N1(["401 : accès refusé"])
    A -->|"oui, donc un profil"| B{"<b>2. Pas trop ?</b><br/>débit et places"}
    B -->|"trop"| N2(["429 ou 503 : réessayez"])
    B -->|"d'accord"| C{"<b>3. Modèle<br/>joignable ?</b>"}
    C -->|"non"| N3(["503 : réessayez"])
    C -->|"oui"| D["<b>4. Répondre</b><br/>assistant du projet 8"]
    D --> R(["Réponse + source"])
    R -.-> U(["Avis : utile ou non"])
```

Chaque issue est comptée et laisse une ligne dans le journal. La question elle-même n'y est jamais écrite.

## L'architecture en vues C4

Bleu foncé pour les personnes, bleu pour notre système, gris pour l'extérieur.

### Niveau 1, contexte : qui s'en sert, et avec quoi ?

*Pour tout le monde, y compris la direction.*

```mermaid
flowchart TB
    T["<b>Technicien</b><br/>[Personne]<br/>pose une question,<br/>donne son avis"]:::personne
    E["<b>Exploitant</b><br/>[Personne]<br/>déploie et surveille"]:::personne
    S["<b>Service documentaire</b><br/>[Système]<br/>répond avec une preuve,<br/>selon les droits"]:::systeme
    L["<b>Modèle de langage</b><br/>[Système externe]<br/>local ou hébergé"]:::externe
    O["<b>Outil de supervision</b><br/>[Système externe]<br/>à brancher"]:::externe
    T -->|"question"| S
    E -->|"nouvelle version"| S
    S -->|"question + passages<br/>autorisés"| L
    O -.->|"relève les mesures"| S
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### Niveau 2, conteneurs : qu'est-ce qui tourne, et où ?

*Pour l'équipe technique.*

```mermaid
flowchart TB
    N["<b>Entrée unique</b><br/>[Service Kubernetes]<br/>répartit les questions"]:::conteneur
    subgraph K["Cluster Kubernetes, espace « assistant »"]
        A1["<b>Assistant, exemplaire 1</b><br/>[Python, FastAPI]"]:::conteneur
        A2["<b>Assistant, exemplaire 2</b><br/>[Python, FastAPI]"]:::conteneur
        C[("<b>Empreintes des clés</b><br/>[Secret Kubernetes]")]:::conteneur
        M["<b>Simulateur de modèle</b><br/>[Python]<br/>pour les épreuves"]:::conteneur
    end
    H["<b>Vrai modèle</b><br/>[Système externe]<br/>API compatible OpenAI"]:::externe
    N --> A1
    N --> A2
    A1 -->|"lit"| C
    A2 -->|"lit"| C
    A1 --> M
    A2 --> M
    A1 -.->|"au choix"| H
    A2 -.->|"au choix"| H
    classDef conteneur fill:#2f7fc1,color:#fff,stroke:#1f5f94
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

Les documents sont dans l'image : une version du service correspond à une version du corpus.

### Niveau 3, composants : comment le programme est-il organisé ?

*Pour les développeurs. Une flèche signifie « utilise ».*

```mermaid
flowchart TB
    subgraph P["Assistant [Conteneur]"]
        S["<b>API</b><br/>service.py<br/>routes, journal, mesures"]:::composant
        G["<b>Garde</b><br/>garde.py<br/>clés, débit, disjoncteur"]:::composant
        A["<b>Assistant</b><br/>projet 8<br/>droits, recherche, preuve"]:::composant
        L["<b>Client du modèle</b><br/>commun/llm.py<br/>appel avec délai maximal"]:::composant
    end
    S --> G
    S --> A
    S --> L
    classDef composant fill:#85bbf0,color:#000,stroke:#5d9bd5
```

## Changer de version sans interrompre personne

```mermaid
sequenceDiagram
    autonumber
    actor E as Exploitant
    participant K as Kubernetes
    participant A as Version 1.0
    participant B as Version 1.1
    actor T as Techniciens

    T->>A: questions
    E->>K: déployer la 1.1
    K->>B: démarre un exemplaire
    loop Toutes les 2 secondes
        K->>B: es-tu prêt ?
    end
    alt La 1.1 répond « prête »
        T->>B: questions
        K->>A: ne prends plus de question, puis arrête-toi
        A-->>T: finit les réponses en cours
        Note over K: même chose pour l'exemplaire suivant
    else Elle ne démarre pas
        Note over K,A: la 1.0 reste en place
        T->>A: questions, sans rien remarquer
    end
```

## Les problèmes résolus

| Problème | Réponse | Où |
|---|---|---|
| N'importe qui peut appeler l'assistant | Une clé par client, stockée sous forme d'empreinte | `charger_cles` dans [`garde.py`](garde.py) |
| Un client prétend avoir d'autres droits | Le profil vient de la clé, jamais de la question | `client` dans [`service.py`](service.py) |
| Un client accapare le service | Débit maximal par client, nombre de places limité | `Debit`, `places` |
| Le modèle ne répond plus | Délai maximal, message clair, puis pause des appels | `Disjoncteur` |
| Une version ne démarre pas | Elle ne reçoit aucune question, l'ancienne reste | `readiness_probe` dans [`main.tf`](terraform/main.tf) |
| Une mise à jour coupe des réponses en cours | L'ancien exemplaire finit avant de s'arrêter | `pre_stop` |
| Un exemplaire plante | Un second prend le relais | `replicas` |
| On ne sait pas ce qui s'est passé | Une ligne de journal par question, des compteurs | `journaliser`, `/metrics` |
| On ne sait pas si c'est utile | Un avis sur chaque réponse | `/questions/{id}/avis` |

## Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Ne pas réécrire** l'assistant | Une version « production » à part | Un seul cœur à tester : ses mesures restent valables |
| **FastAPI** | Flask, Django | Contrôle les entrées d'après les types, et documente l'API tout seul |
| **Clé stockée en empreinte** | Clé en clair | Si le fichier fuit, les clés ne sont pas utilisables |
| **« Prêt » sans tester le modèle** | Vérifier aussi le modèle | Sa panne retirerait tous les exemplaires d'un coup |
| **Refuser vite** quand c'est plein | Mettre en file | Une file qui s'allonge fait attendre tout le monde, puis échouer |
| Image en **deux étapes**, liste blanche de fichiers | Copier tout le dossier | 130 Mo, sans outil de construction, et un `.env` ne peut pas y entrer |
| **Terraform** | Commandes `kubectl` à la main | L'installation se relit, se rejoue et se compare |
| **Kubernetes local** (`kind`) | Compte cloud | Gratuit, jetable, et ce sont les mêmes fichiers de déploiement |
| **Épreuves de panne** | Croire la configuration | Elles ont révélé trois erreurs invisibles dans les fichiers |

## Les notions à maîtriser

- **Image et conteneur :** l'image est le programme emballé avec tout ce qu'il lui faut. Le conteneur est cette image en train de tourner.
- **Kubernetes :** un gestionnaire de conteneurs. On lui décrit l'état voulu, il le maintient : si un exemplaire tombe, il le remplace.
- **Infrastructure en code (Terraform) :** l'installation est décrite dans des fichiers relus et versionnés, au lieu d'être faite à la main.
- **Vivant ou prêt :** « vivant » veut dire qu'il tourne, sinon on le redémarre. « Prêt » veut dire qu'il peut recevoir des questions, sinon on ne lui en envoie pas.
- **Mise à jour progressive :** la nouvelle version démarre et fait ses preuves avant que l'ancienne s'arrête.
- **Disjoncteur :** après plusieurs pannes de suite, on cesse d'appeler le modèle quelques secondes, puis on fait un seul essai.
- **Observabilité :** pouvoir comprendre de l'extérieur ce que fait le service, grâce au journal et aux mesures.
- **Moindre privilège :** le programme ne tourne pas en administrateur, ne peut pas modifier ses fichiers et n'a pas accès à Kubernetes.

## Questions probables en entretien

**Qu'est-ce qui sépare un prototype d'un service ?**
Le comportement quand quelque chose se passe mal. Ici, le programme est le même dans les deux cas. Avec un déploiement minimal, une mauvaise version arrête tout jusqu'au retour arrière. Avec le déploiement complet, personne ne s'en aperçoit : le [tableau de résultats](README.md#résultats) le chiffre.

**Pourquoi Kubernetes, et pas un simple serveur ?**
Pour un seul petit service, un serveur avec Docker suffirait souvent. Kubernetes se justifie quand l'entreprise l'a déjà, ou quand plusieurs services partagent les mêmes règles. Je l'ai choisi ici pour montrer la mise à jour sans coupure et le remplacement automatique.

**Que se passe-t-il si le modèle tombe ?**
L'utilisateur reçoit un message clair, et le service cesse d'insister pendant quelques secondes. Les exemplaires restent « prêts » : si la panne du modèle les rendait « non prêts », Kubernetes les retirerait tous et l'utilisateur verrait une erreur réseau incompréhensible.

**Que reste-t-il de fragile ?**
Le modèle figé, qui fait attendre 20 secondes. On peut réduire le délai, mais on couperait alors de vraies réponses un peu longues. La bonne suite est un modèle de secours, comme dans le [projet 7](../p07_passerelle_frugale/).

**Comment savez-vous que votre sécurité fonctionne ?**
Je l'essaie. C'est ainsi que j'ai découvert que mes règles réseau étaient acceptées mais sans effet sur mon poste. Un fichier de configuration décrit une intention, pas un résultat.

**Où sont les secrets ?**
Ni dans l'image, ni dans le dépôt, ni dans Terraform, qui les écrirait en clair dans son fichier d'état. Le service ne connaît que l'empreinte des clés de ses clients.

**Combien de temps pour revenir en arrière ?**
On redéploie le numéro de version précédent, avec la même commande. C'est pour cela que chaque image porte un numéro, et jamais « latest ».

**Et l'adoption par les métiers ?**
Le service recueille un avis sur chaque réponse et compte les refus. Ce sont les deux premiers chiffres que je regarderais chaque semaine avec les utilisateurs. Je n'ai pas de résultat à montrer là-dessus : personne ne s'en est encore servi.
