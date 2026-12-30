# 9. Du prototype au service : le même assistant, prêt à être exploité

**Département :** DSI, maintenance · **Contexte :** l'assistant du projet 8, dans l'électronique de défense

**Pour comprendre et présenter le projet :** [explication détaillée, schémas C4 et schéma de séquence](EXPLICATION.md)

## Le problème

L'assistant du [projet 8](../p08_rag_securise/) répond juste, mais c'est un programme lancé à la main sur un poste. Avant de le confier à des techniciens, il faut répondre à d'autres questions : qui a le droit de l'appeler ? Que voit l'utilisateur quand le modèle tombe ? Peut-on livrer une correction en pleine journée ? Et si la correction est mauvaise ?

## La solution

Le cœur de l'assistant n'est pas réécrit. Autour de lui :

1. **Une API** ([`service.py`](service.py)) : la clé d'accès donne le profil, donc les droits. Le profil n'est jamais lu dans la question.
2. **Des protections** ([`garde.py`](garde.py)) : débit par client, nombre de questions simultanées, délai maximal et disjoncteur sur le modèle.
3. **De quoi comprendre** : une ligne de journal par question, sans son texte, des compteurs au format Prometheus, et un avis « utile ou non » sur chaque réponse.
4. **Une image** ([`Dockerfile`](Dockerfile)) de 130 Mo, sans droits d'administrateur ni secret. Seuls les fichiers listés y entrent.
5. **Un déploiement décrit en code** ([`terraform/`](terraform/)) sur un Kubernetes local. Aucun compte cloud n'est nécessaire.

## Résultats

Six utilisateurs simulés enchaînent les questions pendant 20 à 25 secondes, et un incident survient au bout de 5 secondes. Un simulateur remplace le modèle : il répond en une demi-seconde. Les deux colonnes utilisent **le même programme**. Seul le déploiement change :

- **Déploiement minimal :** un exemplaire, aucun contrôle de santé.
- **Déploiement complet :** deux exemplaires, contrôles de santé, arrêt en douceur.

Questions restées sans réponse, sur trois passages :

| Incident | Déploiement minimal | Déploiement complet |
|---|---|---|
| Nouvelle version | 81 sur 782 (2 s de coupure) | **0 sur 859** |
| Nouvelle version qui ne démarre pas | 275 sur 569 (panne jusqu'au retour arrière) | **0 sur 862** |
| Exemplaire arrêté net | 132 sur 599 (5 s de coupure) | 15 sur 683 |

Deux exemplaires ne suppriment pas tout : les réponses que l'exemplaire écrivait au moment du plantage sont perdues. L'utilisateur doit reposer sa question.

**Soixante utilisateurs à la fois** (un passage de 15 s) : 239 réponses avec un exemplaire, 448 avec deux. Les autres reçoivent en 1 s environ un message « réessayez ». Personne n'attend plus de 3 secondes.

### Quand le modèle tombe

Ici, les deux exemplaires ne servent à rien, puisqu'ils dépendent du même modèle. Un passage par cas :

| Panne | Ce que voit l'utilisateur |
|---|---|
| Modèle arrêté 15 s | Jusqu'à 20 s d'attente pour les premiers, puis un message clair et immédiat. Le service refuse encore quelques questions après le retour du modèle, le temps de le réessayer |
| Modèle figé 30 s, qui accepte la question sans répondre | Six utilisateurs attendent 20 s puis reçoivent un message clair. Les suivants attendent le retour du modèle |

Le modèle figé est le cas le moins bien traité : le disjoncteur compte les pannes, et une panne met 20 secondes à se déclarer.

### Avec un vrai modèle

Trois questions posées au service déployé, avec DeepSeek V4.1 Flash hébergé : réponse juste avec sa source, refus pour un profil non autorisé, réponse juste pour l'expert. Environ 2 secondes chacune. C'est une vérification de branchement ; la qualité des réponses est mesurée dans le projet 8.

Toutes les mesures sont dans [`epreuves.jsonl`](epreuves.jsonl).

## Trois erreurs que seuls les essais ont montrées

- **Un isolement réseau qui n'isole pas.** Les [règles](terraform/reseau.tf) interdisent au conteneur de joindre Internet. Kubernetes les a acceptées sans un mot, et le conteneur joignait quand même Internet : le noyau de WSL n'a pas la fonction nécessaire. Sur ce poste, **ces règles ne protègent donc pas**. Ailleurs, il faut refaire l'essai avant de s'y fier.
- **Une épreuve qui n'éprouvait rien.** Ma première « panne du modèle » donnait un résultat parfait. En réalité, le simulateur finissait tranquillement son travail avant de s'arrêter. Les pannes sont maintenant brutales.
- **Un réglage de sécurité annulé en silence.** Le module Terraform ajoutait à chaque conteneur « peut tourner en administrateur ». Le mode restreint de Kubernetes a bloqué le démarrage.

## Lancer

Les tests n'ont besoin que de Python :

```bash
uv run pytest tests/test_p09.py
```

Le cluster local demande Docker et [kind](https://kind.sigs.k8s.io/) 0.33, sous Linux ou WSL. Depuis la racine du dépôt :

```bash
bash p09_prototype_service/local.sh creer       # cluster et clés d'accès au hasard
bash p09_prototype_service/local.sh versions    # construit les images
bash p09_prototype_service/local.sh deployer    # http://localhost:8089/docs
python3 -m p09_prototype_service.epreuves service
bash p09_prototype_service/local.sh supprimer
```

Les clés des quatre profils sont dans `p09_prototype_service/local/cles.txt`, exclu de git. Sous WSL, garder un terminal ouvert, sinon la distribution s'éteint, et le cluster avec elle.

Pour un vrai modèle, créer le secret, puis redéployer :

```bash
bash p09_prototype_service/local.sh k -n assistant create secret generic modele --from-env-file=/dev/stdin < .env
bash p09_prototype_service/local.sh deployer -var=modele=<nom-du-modèle>
```

## Limites

- **Un seul poste.** Le cluster n'a qu'un nœud : la perte d'une machine entière n'est pas testée.
- **Pas de HTTPS** ni d'annuaire d'entreprise. Des clés fixes conviennent à une démonstration ; en réel, il faudrait la connexion unique de l'entreprise.
- **Chaque exemplaire compte de son côté.** Avec deux exemplaires, un client peut poser jusqu'à deux fois le débit prévu. Un compteur partagé réglerait cela, au prix d'un composant de plus.
- **Le journal n'est pas conservé.** Il est écrit sur la sortie standard, à collecter par un outil qui n'est pas fourni. Aucune alerte n'est branchée.
- **L'état de Terraform est un fichier local.** À plusieurs, il faut un stockage partagé avec verrou.
- **L'adoption n'est pas mesurée.** L'avis des utilisateurs est recueilli, mais personne n'a encore utilisé ce service.
