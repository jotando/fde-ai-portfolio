# 18. Chiffrer une offre : quel coût et quel délai peut-on vraiment promettre ?

**Département :** offres et ingénierie · **Contexte :** surveillance de sites sensibles

**Pour comprendre et présenter le projet :** [du besoin aux choix techniques, avec schémas](EXPLICATION.md)

## Le problème

Pour répondre à un appel d'offres, chaque équipe donne une charge « probable ». On les additionne, on ajoute une marge, on annonce une date. Puis un lot nouveau dérape, deux lots attendent les mêmes développeurs, et le projet perd de l'argent.

## La solution

Aucun modèle de langage ici : un devis doit pouvoir être recalculé et expliqué.

1. **Apprendre du passé** ([`devis.py`](devis.py)) : de combien les projets terminés ont-ils dépassé, selon que le lot était connu, nouveau ou de recherche ?
2. **Chiffrer** : cinq méthodes, de la simple addition à la simulation. Objectif : tenir le prix 8 fois sur 10.
3. **Planifier** ([`planning.py`](planning.py)) : placer les lots semaine par semaine sans dépasser les équipes, puis recommencer avec des charges qui varient.

## Résultats

8 000 offres fictives, réparties entre 20 entreprises qui ont chacune 40 projets passés. Ces tirages n'ont pas servi pendant les essais.

| Méthode | Devis tenus | Offres sans recherche | Offres avec plus de 30 % de recherche | Annoncé / réel |
|---|---|---|---|---|
| Addition des charges probables | 10 % | 16 % | 3 % | 0,84 |
| Même marge pour toutes les offres, calculée sur le passé | 80 % | 92 % | 57 % | 1,14 |
| **Barème par type de lot** | 78 % | 81 % | 75 % | **1,11** |
| Simulation qui croit les estimations | 56 % | 63 % | 46 % | 1,03 |
| Simulation calée sur le passé | 79 % | 80 % | **79 %** | 1,12 |

Délais, sur 1 200 de ces offres :

| Délai annoncé | Tenu |
|---|---|
| Enchaînement des lots, sans regarder qui est disponible | 9 % |
| Avec les équipes disponibles | 23 % |
| **Avec les équipes et l'incertitude** | **81 %** |

**Ce que j'en retiens :**

- **Une marge unique donne une bonne moyenne et de mauvais prix.** Elle est trop chère pour les offres simples, et trop basse pour les offres risquées.
- **Pour le prix, un barème suffit presque.** Un tableau de trois coefficients fait à peu près aussi bien que la simulation. Je commencerais par lui.
- **Une simulation mal nourrie rassure à tort.** Celle qui croit les estimations annonce 80 % et en tient 56 %.
- **Pour le délai, la simulation devient utile.** Le barème ne voit ni les files d'attente ni les lots qui se bloquent.
- **Il faut un passé.** Avec 10 projets terminés au lieu de 40, la simulation calée ne tient plus que 75 % des prix et 76 % des délais.

Sur l'offre d'exemple ([`offre.toml`](offre.toml)), le programme montre aussi où renforcer : une personne de plus au logiciel fait gagner 12 semaines, dans les autres équipes rien.

## Lancer

```bash
uv run python -m p18_devis_offre             # l'offre d'exemple, quelques secondes
uv run python -m p18_devis_offre mesurer     # la comparaison, moins d'une minute
```

## Limites

- Tout est simulé. J'ai choisi les dépassements du monde fictif, et la simulation calée en suppose la bonne forme, ce qui l'avantage. Ces chiffres comparent des méthodes, ils ne prédisent pas un gain réel.
- Les résultats varient d'une entreprise à l'autre : de 71 % à 89 % de prix tenus pour la simulation calée.
- Le prix de vente, la concurrence, les achats et l'inflation ne sont pas traités. Tenir son coût ne veut pas dire gagner l'offre.
- Le planning suit une règle simple de priorité. Il respecte les équipes, mais ne garantit pas le délai le plus court possible.
- Une équipe est un nombre de personnes : les compétences individuelles et les congés n'y sont pas.
