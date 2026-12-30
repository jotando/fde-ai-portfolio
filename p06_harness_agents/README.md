# 6. Harness d'agents : fiabiliser et gouverner une flotte

**Département :** DSI, plateforme d'agents · **Contexte :** une banque du commerce, du type Oney, qui veut passer de quelques agents à une flotte · **Suite du** [projet 5](../p05_agent_litiges/)

**Pour comprendre et présenter le projet :** [explication détaillée, schémas C4 et schéma de séquence](EXPLICATION.md)

## Le problème

Au projet 5, un petit modèle tournait en boucle et rendait 4 dossiers sur 7 à un humain. Le réflexe est de prendre un plus gros modèle. La question posée ici : **peut-on obtenir mieux du même modèle, en améliorant ce qui l'entoure ?**

Et à l'échelle d'une banque, une autre question s'ajoute : qui a le droit de tourner, avec quel modèle, et que se passe-t-il en cas de panne ?

## La solution

### Fiabiliser un agent ([`harness.py`](harness.py), [`missions.py`](missions.py))

- **Ne proposer que l'utile et le permis.** À chaque étape, le schéma de réponse ne contient que les appels possibles : pas de lecture déjà faite, pas d'identifiant inconnu, pas d'action interdite.
- **Contre-lecture.** Avant une conclusion qui dépend des messages, une seconde question, fermée, est posée sans montrer la réponse de l'agent. Un désaccord part à un humain.
- **Tout est borné :** étapes, temps, répétitions. Une panne passagère est relancée.
- **Le code revérifie toujours,** car tous les fournisseurs n'appliquent pas le schéma demandé.

### Gouverner la flotte ([`flotte.py`](flotte.py), [`registre.toml`](registre.toml))

- **Registre :** chaque agent a un responsable, un niveau de risque, un budget et des seuils de qualité.
- **Certificat :** un agent ne tourne qu'avec un modèle sur lequel il a été évalué. Changer la version, la consigne déclarée, le budget ou le modèle annule le certificat.
- **Zéro mauvaise action exigé.** Une escalade est acceptable, une erreur sûre d'elle ne l'est pas.
- **Disjoncteur et secours :** un modèle en panne est coupé, remplacé, puis réessayé automatiquement.
- **Supervision et arrêt d'urgence** par agent.

## Résultats

### Même modèle, même tâche, avec et sans harness

Douze nouveaux dossiers, écrits et figés avant le premier essai, puisque ceux du projet 5 avaient servi à comprendre ses échecs. La règle fixe y obtient 6 sur 12.

| Modèle | Essais | Bonnes actions, avant → après | Mauvaises actions, avant → après | Certifié |
|---|---|---|---|---|
| DeepSeek v4.1 Flash (hébergé) | 36 | 31 → 34 | 0 → 0 | oui |
| Mistral Small 24B (hébergé) | 36 | 20 → 32 | 10 → 0 | oui |
| Qwen3.6 35B (hébergé) | 36 | 3 → 32 | 0 → 0 | oui |
| Qwen2.5-Coder 7B (local, processeur) | 12 | 6 → 9 | 2 → 0 | **non** |

« Avant » est la boucle du projet 5, « après » est le harness. Trois passages par modèle hébergé, un seul en local (environ 95 s par dossier). Les dossiers restants sont confiés à un humain. Pour être certifié, il faut 80 % de bonnes actions et aucune mauvaise.

Ce que j'en retiens :

- **Aucune mauvaise action observée avec le harness**, contre 12 avant. C'est le résultat le plus important.
- **Le gain dépend du modèle.** Qwen3.6 tournait en boucle sur presque tous les dossiers : il devient utilisable. DeepSeek, déjà bon, gagne peu.
- **Le petit modèle local est plus sûr, mais pas assez fiable.** Avec 9 sur 12, il reste sous le seuil et la flotte refuse de le faire tourner. Le harness ne remplace pas le choix du modèle.
- **La contre-lecture a un prix :** elle arrête aussi des conclusions justes (H04, en local).

L'agent d'appels d'offres du [projet 4](../p04_genai_appels_offres/) passe par la même flotte : 21 sur 21 avec Mistral Small et avec Qwen3.6.

### Panne simulée

2 000 missions, dont 400 pendant une panne totale du modèle principal. Aucun vrai modèle n'est appelé.

| Configuration | Missions servies | Appels au modèle principal |
|---|---|---|
| Relances seules | 1 600 | 2 857 |
| + modèle de secours | 2 000 | 2 857 |
| + disjoncteur | 2 000 | 1 725 |

Le secours sauve les missions. Le disjoncteur évite de s'acharner sur un modèle en panne.

## L'erreur qui a changé la conception

Ma première version supprimait bien les boucles. Mais le petit modèle, enfin capable d'aller au bout, concluait **à tort** sur deux dossiers d'essai, alors qu'avant il les rendait à un humain. Le taux d'achèvement montait et la sécurité baissait.

D'où la contre-lecture, et l'indicateur suivi en premier : le nombre de mauvaises actions, avant le nombre de bonnes. Les réglages ont été faits sur les dossiers du projet 5, jamais sur les douze nouveaux.

## Lancer

```bash
uv run python -m p06_harness_agents panne                          # sans LLM
uv run python -m p06_harness_agents comparer                       # avec le modèle configuré
uv run python -m p06_harness_agents certifier qualification_ao
```

## Limites

- Douze dossiers fictifs, écrits par l'auteur du harness : le jeu montre un effet, pas un taux de fiabilité.
- Le gain vient de l'ensemble (schéma, actions limitées selon le motif, contre-lecture). Je n'ai pas mesuré la part de chacun.
- Une partie du gain vient de règles métier ajoutées au harness, et non de l'IA : un doublon ne peut par exemple mener qu'à un rejet ou à une escalade.
- La contre-lecture utilise le même modèle : deux lectures peuvent se tromper ensemble.
- Registre et certificats sont des fichiers, et l'état est en mémoire. En production : base partagée, signatures, droits d'accès et traces OpenTelemetry.
