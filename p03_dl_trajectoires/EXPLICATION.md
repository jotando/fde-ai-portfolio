# Comprendre la reconnaissance de trajectoires, et savoir l'expliquer

## 1. Le besoin

**En une minute.** À sa façon de marcher, on reconnaît de loin quelqu'un qui se promène, qui cherche ses clés ou qui attend le bus. Un navire aussi a une démarche : un chalutier alterne lent et rapide, un navire en attente tourne en rond, un navire en panne dérive. Le programme reconnaît cette démarche.

Un opérateur surveille des milliers de navires. Il ne peut pas regarder chaque trajectoire, mais une dérive non vue peut finir en accident.

**Ce qu'il faut réussir :** classer seul les cas clairs, confier les cas douteux à l'opérateur, et tenir quand le signal se dégrade.

## 2. La solution

```mermaid
flowchart TB
    T(["128 relevés :<br/>vitesse et changement de cap"]) --> C["<b>1. Trois couches de convolution</b><br/>repèrent de petits motifs,<br/>puis des motifs de motifs"]
    C --> M["<b>2. Résumer</b><br/>moyenne et maximum<br/>de chaque motif"]
    M --> P["<b>3. Quatre probabilités</b><br/>transit, pêche, dérive, attente"]
    P --> S{"confiance<br/>d'au moins 90 % ?"}
    S -->|"oui"| A(["Classé automatiquement"])
    S -->|"non"| O(["Opérateur"])
```

En face, une méthode classique : on calcule des variables à la main, puis une forêt aléatoire décide.

### Vue C4, contexte : qui s'en sert, et avec quoi ?

```mermaid
flowchart TB
    U["<b>Opérateur</b><br/>[Personne]<br/>examine les cas douteux"]:::personne
    S["<b>Reconnaissance<br/>de comportement</b><br/>[Système]"]:::systeme
    B["<b>Positions des navires</b><br/>[Système externe]<br/>simulées ici"]:::externe
    B -->|"trajectoires"| S
    S -->|"comportement,<br/>ou doute"| U
    classDef personne fill:#08427b,color:#fff,stroke:#052e56
    classDef systeme fill:#1168bd,color:#fff,stroke:#0b4884
    classDef externe fill:#6b6b6b,color:#fff,stroke:#4d4d4d
```

### L'apprentissage, puis l'usage

```mermaid
sequenceDiagram
    autonumber
    participant D as Trajectoires
    participant R as Réseau
    participant V as Validation
    actor O as Opérateur
    loop À chaque époque
        D->>R: lots de 64 trajectoires étiquetées
        R->>R: se trompe, puis ajuste ses poids
        R->>V: score sur 500 trajectoires à part
        V->>V: garde la meilleure version
    end
    D->>R: trajectoire nouvelle
    alt Confiance d'au moins 90 %
        R-->>O: classement
    else Doute
        R->>O: à examiner
    end
```

## 3. Les choix techniques, argumentés

| Choix | Autre possibilité | Pourquoi ce choix |
|---|---|---|
| **Convolution à une dimension** | Réseau récurrent, transformeur | Un même motif peut apparaître à tout moment : le même petit filtre glisse sur tout le signal. Peu de poids, apprentissage en quelques secondes |
| Signal **vitesse + changement de cap** | Latitude et longitude | Une pêche en Bretagne et une pêche au Sénégal doivent se ressembler |
| **Moyenne et maximum** en sortie | L'un des deux | La moyenne dit « combien de temps », le maximum dit « est-ce arrivé une fois » |
| **BatchNorm** entre les couches | Rien | Garde les valeurs à une échelle stable : l'apprentissage est plus rapide et plus sûr |
| **Validation à part** pour choisir l'époque | Choisir sur le test | Choisir sur le test, c'est se noter soi-même |
| Une **forêt** en face, avec variables d'expert | Comparer à rien | C'est la vraie question du client : le réseau vaut-il le coup ? |
| Tester avec un **bruit jamais vu** | Un seul test facile | En conditions normales, tout le monde fait 99 %. La différence se voit quand le signal se dégrade |
| Seuil de confiance à **90 %** | Toujours répondre | On échange un peu d'automatisation contre moins d'erreurs |

**Le résultat à savoir expliquer.** Appris sur mer normale, le réseau reste à 99,2 % quand le bruit augmente de moitié, contre 88,0 % pour la forêt experte. Mais si l'on montre du bruit pendant l'apprentissage, la forêt remonte à 99,1 %. **La variété des données compte donc autant que l'algorithme.**

## Les notions à maîtriser

- **Neurone, poids :** une addition pondérée. Apprendre, c'est ajuster les poids.
- **Convolution :** un petit filtre qui glisse sur le signal et réagit à un motif.
- **Époque :** un passage complet sur les données d'apprentissage.
- **Fonction de perte :** mesure l'erreur. Ici, l'entropie croisée, qui punit surtout les erreurs faites avec assurance.
- **Descente de gradient :** à chaque erreur, un petit pas dans la direction qui la réduit.
- **Robustesse :** garder un bon niveau quand les données diffèrent de l'apprentissage.
- **Confiance :** un réseau peut être sûr de lui et se tromper. On vérifie sur des données que 90 % annoncés valent bien 90 %.

## Questions probables en entretien

**Pourquoi ne pas toujours choisir le réseau ?**
Parce qu'à données variées, la forêt fait presque aussi bien, s'explique mieux et s'entretient plus facilement. Je choisirais le réseau si une dégradation imprévue est probable et si l'équipe sait le maintenir.

**Que se passe-t-il face à un comportement inconnu ?**
Le réseau choisira quand même une des quatre classes, parfois avec assurance. En réel, il faudrait une détection des cas étranges et des exemples « autre ».

**Vos scores sont-ils réalistes ?**
Non. Les trajectoires simulées sont plus nettes que de vraies données. La comparaison entre méthodes m'intéresse, pas le niveau absolu.
