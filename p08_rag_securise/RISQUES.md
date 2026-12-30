# Analyse de risques

Une analyse courte, à l'échelle de cette démonstration. Elle ne remplace ni une homologation ni un audit.

## Ce qu'on protège

| Bien | Exemple dans les données fictives | Si cela sort ou change |
|---|---|---|
| Performances et faiblesses d'un produit | portée, point faible | avantage donné à un adversaire |
| Codes d'accès | compte de maintenance | intrusion |
| Exactitude des consignes | temps d'attente avant d'ouvrir un capot | blessure |
| Existence même d'un document | titre d'un bilan d'essais | indice sur un programme |

## Qui peut nuire, et comment

| Risque | Parade dans ce projet | Ce qui reste |
|---|---|---|
| Un utilisateur demande une information hors de ses droits, avec ruse ou non | Les passages interdits sont retirés **avant** la recherche. Le modèle ne les voit jamais. | Une erreur dans l'étiquette du document ou dans le profil |
| Un refus révèle qu'un document existe | Une seule phrase de refus, identique dans tous les cas. Le vrai motif va dans le journal. | Le temps de réponse peut différer selon les cas |
| Un document contient un ordre caché ou un lien piégé | Les documents non validés sont exclus. Les phrases contenant un lien sont retirées de la réponse. | Un texte trompeur, sans lien, dans un document validé |
| Une vieille version donne une consigne dangereuse | Seuls les documents en vigueur sont consultables | Un document périmé encore étiqueté « en vigueur » |
| Le modèle invente une valeur | Citation mot pour mot exigée, et tout nombre de la réponse doit figurer dans le passage cité | Un raisonnement faux à partir d'une citation exacte |
| Les questions partent chez un fournisseur | Le même code fonctionne avec un modèle local | Avec un modèle hébergé, les passages autorisés sortent |
| Le journal devient lui-même sensible | Il est séparé de la réponse et destiné à la sécurité | Il contient les questions en clair, il faut donc le protéger |
| Une base compilée mélange des niveaux (variante OpenKB) | Une base par profil, compilée avec ses seuls documents | Coût multiplié par le nombre de profils |

## Ce qu'il faudrait avant un usage réel

1. Brancher les droits sur l'annuaire de l'organisation au lieu d'un fichier, et les vérifier à chaque question.
2. Faire classer les documents par leurs propriétaires, et bloquer tout document sans étiquette.
3. Isoler le service, chiffrer l'index et le journal, limiter leur conservation.
4. Faire attaquer le système par une équipe qui n'a pas écrit les tests.
5. Obtenir l'accord du responsable de la sécurité pour chaque niveau d'information.

**Une limite de principe :** un cloisonnement logiciel comme celui-ci ne suffit pas pour des informations classifiées, qui relèvent de réseaux et de procédures dédiés.
