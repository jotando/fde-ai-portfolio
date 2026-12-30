# 7. Passerelle IA frugale : le bon modèle, au bon endroit

**Département :** production, DSI industrielle · **Contexte :** un industriel de l'aéronautique multi-sites, du type Airbus Atlantic

**Pour comprendre et présenter le projet :** [explication détaillée, schémas C4 et schéma de séquence](EXPLICATION.md)

## Le problème

Vingt sites veulent utiliser l'IA. Si chacun branche ses outils sur le fournisseur de son choix, quatre questions restent sans réponse : que coûte-t-elle, quelles données sortent, que se passe-t-il quand le réseau tombe, et que faire quand un modèle est retiré du catalogue ?

Cas retenu : trier les messages d'atelier. « Les raidisseurs sont à quai mais personne ne les amène » doit aller à la logistique, avec l'information que le poste est arrêté.

## La solution

Toutes les demandes passent par un point unique, qui applique quatre règles ([`passerelle.py`](passerelle.py)) :

1. **Une demande sensible ne quitte jamais le site.** Le code en décide, d'après le programme *et* le texte ([`confidentialite.py`](confidentialite.py)). Les noms, matricules et téléphones sont masqués dans tous les cas.
2. **Le modèle le moins cher qui a prouvé sa qualité répond.** Les suivants servent de secours ([`selection.py`](selection.py)).
3. **Sur le site, deux avis doivent concorder,** celui du modèle local et celui des mots-clés. Sinon, un humain tranche.
4. **Réseau coupé, le site prend le relais.** Une demande incertaine attend dans une file, sauf si quelqu'un est peut-être en danger.

S'y ajoutent un cache, un budget, un journal, et le disjoncteur du [projet 6](../p06_harness_agents/).

## Résultats

48 messages de test, figés avant le premier essai, dont 15 sensibles. Chaque modèle y a répondu une fois. Les politiques sont comparées sur ces mêmes réponses, [enregistrées dans le dépôt](donnees/reponses/) : tout le monde peut refaire le calcul sans clé d'API.

| Politique | Justes | Faux | Vers un humain | € pour 1 000 | Demandes sensibles sorties |
|---|---|---|---|---|---|
| Mots-clés, sans IA | 34 | 14 | 0 | 0 | 0 |
| Tout vers le petit modèle, Mistral Small 24B | 45 | 3 | 0 | 0,045 | **15** |
| Tout vers un gros modèle, Mistral Medium 128B | 44 | 4 | 0 | 0,616 | **15** |
| Tout vers le modèle du site, Qwen3.8 9B Coder | 38 | 10 | 0 | matériel | 0 |
| Passerelle avec vote (écartée) | 38 | 5 | 5 | 0,201 | 0 |
| Passerelle, site sans modèle | 30 | 3 | 15 | 0,031 | 0 |
| **Passerelle, Qwen3.8 9B sur le site** | 40 | 3 | 5 | 0,031 | **0** |

Sur les 33 demandes ouvertes, la passerelle fait exactement comme son petit modèle : 30 justes. **Elle n'améliore pas le tri, elle l'encadre.** La commande `comparer` affiche aussi Gemma, DeepSeek et GLM.

Tarifs publics de [Scaleway](https://www.scaleway.com/en/pricing/model-as-a-service/) relevés le 30/12/2026. Le coût du matériel local n'est pas chiffré.

### Ce que vaut le modèle du site

[Qwen3.8 9B Coder](https://ollama.com/LisyNeko/qwen3.8-9b-coder), sur un ordinateur de bureau sans carte graphique, met environ 20 s par message.

Seul, il se trompe sur 4 des 15 demandes sensibles. Avec la règle des deux avis, **10 sont traitées sur place sans erreur et 5 vont à un humain**. Les quatre erreurs sont dans ces cinq-là. La règle retient aussi une bonne réponse, c'est son prix.

Sa réflexion est désactivée. Activée, elle prenait 1 à 2 minutes par message lors d'un court essai, parfois sans aboutir.

### Coupure simulée

2 000 demandes, dont 400 pendant une coupure :

| Pendant la coupure | Site sans modèle | Avec Qwen3.8 9B |
|---|---|---|
| Traitées tout de suite, justes | 0 | 223 |
| Traitées tout de suite, fausses | 0 | 0 |
| En attente du réseau | 283 | 94 |
| Vers un humain (sensible ou danger possible) | 117 | 83 |

Aucune demande n'est perdue. La file en reçoit encore quelques-unes juste après le retour, le temps que le disjoncteur réessaie.

La simulation rejoue les réponses enregistrées sans tenir compte du débit : à 20 s par message, un tel poste traite environ 180 demandes par heure.

## Ce que les mesures ont changé

**Le gros modèle n'est pas meilleur.** J'avais prévu une cascade : le petit modèle d'abord, le gros en cas de doute. Sur trois passages, Mistral Small obtient 45, 45 et 45 sur 48, et Mistral Medium 44, 45 et 43, pour un coût treize fois plus élevé.

**Le vote dégrade le résultat.** Demander l'avis des mots-clés et du gros modèle fait tomber le tri de 30 à 28 justes sur les 33 demandes ouvertes, et multiplie le coût par six. La mise au point montrait déjà le surcoût sans aucun gain. Deux avis faibles l'emportent sur un avis juste. J'ai retiré ce vote et gardé la variante pour la comparaison.

**Un sans-faute peut être de la chance.** Gemma a réussi 48 sur 48 au premier passage, puis 46 et 44. Avec si peu de cas, aucun modèle ne se détache vraiment sur la qualité.

**Le tarif affiché ne suffit pas.** Certains modèles réfléchissent avant de répondre, et ces tokens se paient. Gemma affiche un tarif proche de Mistral Small, mais revient ici huit fois plus cher.

**L'économie en euros reste petite.** À 10 000 messages par jour, l'écart entre le petit et le gros modèle est d'environ 2 000 € par an. Pour ce cas, la confidentialité et la continuité justifient mieux une passerelle que le prix des tokens.

**Les modèles disparaissent.** Pendant ce travail, la version de DeepSeek utilisée aux projets précédents a quitté le catalogue. Avec une passerelle, on retire une ligne et le suivant prend sa place. Sans elle, il faut corriger chaque application.

## Lancer

```bash
uv run python -m p07_passerelle_frugale              # compare les politiques, sans LLM
uv run python -m p07_passerelle_frugale choisir      # classe les modèles, sans LLM
uv run python -m p07_passerelle_frugale coupure      # simule une coupure réseau, sans LLM
uv run python -m p07_passerelle_frugale enregistrer mistral-small-3.2-24b-instruct-2506
uv run python -m p07_passerelle_frugale enregistrer-site LisyNeko/qwen3.8-9b-coder:latest mise_au_point
uv run python -m p07_passerelle_frugale enregistrer-site LisyNeko/qwen3.8-9b-coder:latest test
```

## Limites

- Messages fictifs, écrits et étiquetés par l'auteur. Certains sont discutables : une imprimante en panne relève-t-elle de l'informatique ou de la maintenance ?
- Le filtre de confidentialité repose sur une liste de programmes et de mentions. Il trouve les 15 cas sensibles du test, mais un nom de code absent de la liste passerait. En réel, il s'appuierait sur la classification des documents et bloquerait par défaut.
- La passerelle est une bibliothèque, pas encore un service : ni API, ni authentification, ni quotas par site.
- Le modèle du site n'a été mesuré qu'en un passage, et 15 demandes sensibles ne suffisent pas à garantir « zéro erreur ».
- La coupure est simulée, et la consommation d'énergie n'est pas mesurée.
