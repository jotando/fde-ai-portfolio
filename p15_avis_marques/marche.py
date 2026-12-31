"""Un marché simulé : on connaît la vraie satisfaction, et on ne montre que des avis imparfaits.

Trois défauts courants des avis en ligne sont reproduits :
- les acheteurs en ligne écrivent beaucoup plus que ceux des magasins ;
- certains avis parlent du transporteur, pas du produit ;
- une marque lance une campagne : quelques comptes publient des dizaines d'avis favorables.
"""

import random
from dataclasses import dataclass

MARQUES = ["Alba", "Brise", "Cocagne", "Dorine"]
CANAUX = ("en ligne", "magasin")


@dataclass(frozen=True)
class Avis:
    marque: str
    canal: str
    auteur: int
    etoiles: int
    phrase: str     # identifiant du texte dans le lot
    produit: bool   # vérité cachée : parle-t-il du produit ?


@dataclass(frozen=True)
class Marche:
    avis: list[Avis]
    parts: dict[str, dict[str, float]]  # marque -> canal -> part des ventes, connue par la caisse
    vraie: dict[str, float]             # marque -> satisfaction de tous les acheteurs, inconnue en réalité


def tirer(graine: int, textes: list[dict], par_marque: int = 400) -> Marche:
    alea = random.Random(graine)
    cases: dict[tuple, list[str]] = {}
    for t in textes:
        cases.setdefault((t["theme"] == "livraison", t["satisfait"]), []).append(t["id"])
    avis, parts, vraie = [], {}, {}
    campagne = alea.choice(MARQUES)
    auteur = 0
    for marque in MARQUES:
        en_ligne = alea.uniform(0.1, 0.6)
        parts[marque] = {"en ligne": en_ligne, "magasin": 1 - en_ligne}
        base = alea.uniform(0.55, 0.85)
        satisfaction = {c: min(0.95, max(0.3, base + alea.uniform(-0.1, 0.1))) for c in CANAUX}
        vraie[marque] = sum(parts[marque][c] * satisfaction[c] for c in CANAUX)
        plaintes = alea.uniform(0, 0.35)                 # part des avis en ligne qui visent le transporteur
        for _ in range(par_marque):
            auteur += 1
            canal = "en ligne" if alea.random() < 0.8 else "magasin"
            transport = canal == "en ligne" and alea.random() < plaintes
            content = not transport and alea.random() < satisfaction[canal]
            etoiles = alea.choice((4, 5, 5)) if content else alea.choice((1, 1, 2, 3))
            avis.append(Avis(marque, canal, auteur, etoiles, alea.choice(cases[transport, content]), not transport))
        if marque == campagne:
            for i in range(par_marque // 4):
                avis.append(Avis(marque, "en ligne", -1 - i % 5, 5, alea.choice(cases[False, True]), True))
    alea.shuffle(avis)
    return Marche(avis, parts, vraie)
