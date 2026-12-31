# 3. Deep learning : reconnaître le comportement d'un navire

**Département :** production de service · **Contexte :** un opérateur de surveillance maritime par satellite

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Un opérateur surveille des milliers de trajectoires. Il doit repérer vite celles qui comptent : navire en pêche, à la dérive (panne possible), en attente ou en simple transit.

## Pourquoi du deep learning

L'information est dans la forme du signal : l'alternance lent/rapide d'un chalutier, le demi-tour régulier d'un navire en attente. Un réseau convolutif apprend ces motifs seul, alors qu'une méthode classique demande de les traduire en variables.

## La solution

- Entrée : 128 relevés de vitesse et de changement de cap, avec bruit et positions manquantes.
- [`reseau.py`](reseau.py) : trois couches de convolution, entraînées en quelques secondes sur processeur.
- En face, une forêt aléatoire avec des variables simples, puis avec des variables d'expert.
- Sous 90 % de confiance, la trajectoire part chez un opérateur.

## Résultats

Exactitude sur 2 000 trajectoires simulées :

| Apprentissage | Méthode | Mer normale | Bruit x 1,5 |
|---|---|---|---|
| Mer normale | Forêt, résumés simples | 99,4 % | 70,3 % |
| Mer normale | Forêt, variables expertes | 99,6 % | 88,0 % |
| Mer normale | **Réseau, signal brut** | 99,9 % | **99,2 %** |
| Bruit varié | Forêt, résumés simples | 98,2 % | 98,6 % |
| Bruit varié | Forêt, variables expertes | 99,2 % | 99,1 % |
| Bruit varié | Réseau, signal brut | 99,8 % | 99,2 % |

**Ce que j'en retiens :** le réseau résiste bien mieux à une dégradation **imprévue** du signal. Mais si l'on dispose d'exemples dégradés à l'apprentissage, une forêt fait presque aussi bien, pour moins de complexité.

Cette égalité s'arrête au bruit déjà vu. Avec un bruit x 2, au-delà de l'apprentissage, le réseau reste à 96,9 % quand la forêt experte tombe à 84,4 % (1 000 trajectoires, bruit varié). Avant de proposer un réseau à un client, je vérifierais donc la variété de ses données et le risque de dégradation imprévue.

Avec le réseau appris sur bruit varié, 97 % des trajectoires en mer normale et 93 % en signal dégradé dépassent le seuil de confiance ; plus de 99 % d'entre elles sont bien classées.

**Démarche complète, avec graphiques :** [notebook pas à pas](../notebooks/03_dl_trajectoires.ipynb).

## Lancer

```bash
uv run python -m p03_dl_trajectoires
```

## Limites

- Les trajectoires sont simulées et plus nettes que de vraies données AIS ou balises. Les scores seraient plus bas sur le terrain.
- Suite logique : rejouer la comparaison sur des données AIS publiques, avec des navires absents de l'apprentissage.
