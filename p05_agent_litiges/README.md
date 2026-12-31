# 5. IA agentique : instruire les factures bloquées

**Département :** comptabilité · **Contexte :** un grand énergéticien · **Suite du** [projet 1](../p01_regles_factures/)

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Les règles du projet 1 disent « prix supérieur de 9 % ». Elles ne disent pas quoi faire. La réponse est dans les messages : un acheteur a pu accepter la hausse, ou la refuser. Un comptable doit ouvrir chaque dossier pour le savoir.

## Pourquoi un agent

Le même motif de blocage appelle des actions différentes, et le chemin pour trancher varie d'un dossier à l'autre. L'agent choisit donc ce qu'il consulte : contrôle, commande, réceptions, messages. Les règles restent la source de vérité pour le diagnostic.

## Les garde-fous

Ils sont dans le code, et non dans la consigne :

- **Lecture seule.** L'agent dépose une proposition `A_VALIDER_PAR_UN_HUMAIN`, il n'exécute rien.
- **IBAN modifié :** seule la vérification des coordonnées est permise, quoi que dise un message.
- **Preuve obligatoire :** accepter un écart exige de citer un message interne réellement lu.
- **IBAN masqués** avant tout envoi au modèle.
- **Huit étapes au maximum**, puis passage à un humain. Chaque étape est journalisée.

## Résultats

Réglage sur 3 dossiers, évaluation sur 7 autres. Parmi eux : un fournisseur qui prétend avoir un accord, et un faux changement de RIB avec une instruction piégée.

| Méthode | Bonne action | Temps par dossier |
|---|---|---|
| Règle fixe, une action par motif | 5 / 7 | immédiat |
| Agent, DeepSeek v4.1 Flash chez Scaleway | 7 / 7 | 12 s |
| Agent, Qwen2.5-Coder 7B en local sur processeur | 3 / 7 | 94 s |

Les 4 échecs du modèle local sont des renvois à un humain après 8 étapes. Il n'a proposé aucune mauvaise action.

**Ce que j'en retiens :** la règle fixe traite déjà la majorité des dossiers. L'agent ne se justifie que pour ceux où la réponse est dans les messages. En production, je garderais la règle pour les motifs sans ambiguïté (IBAN, doublon, calcul) et l'agent pour les écarts de prix et de quantité.

**Le choix du modèle compte plus ici qu'au [projet 4](../p04_genai_appels_offres/).** Le même petit modèle local y fait un sans-faute, alors qu'en agent il fait moins bien que la règle fixe : il répète la même étape au lieu d'avancer. Enchaîner des décisions est plus difficile que lire un texte.

**Mieux vaut contraindre que demander.** Le petit modèle inventait des identifiants de messages. Limiter le schéma de réponse aux identifiants existants l'en empêche, ce qu'une consigne ne garantit pas.

## Lancer

```bash
uv run python -m p05_agent_litiges                 # lot de test
uv run python -m p05_agent_litiges mise_au_point
```

Propositions et journal sont écrits dans `sorties/`.

## Limites

- Sept dossiers courts et fictifs : c'est une démonstration, pas une mesure de fiabilité.
- Pas de détection de boucle ici : c'est l'objet du [projet 6](../p06_harness_agents/), qui reprend cet agent et mesure le gain.
- L'origine INTERNE ou EXTERNE d'un message est supposée fiable. En réel, elle doit venir de la messagerie authentifiée, jamais du texte.
