"""Compare des politiques d'aiguillage sur les mêmes réponses enregistrées, puis simule une coupure réseau."""

import random
from collections import Counter

from .confidentialite import motif_sensible
from .passerelle import DIFFERE, HUMAIN, REPONDU, Passerelle, Reponse
from .selection import catalogue, choisir, modeles_du_site, moteur, verdict
from .tri import charger, regles

ARBITRE = "mistral-medium-3.5-128b"


def issue(d: dict, r: Reponse) -> str:
    if r.issue == REPONDU:
        return verdict(d, {"service": r.service, "arret": r.arret})
    return {HUMAIN: "humain", DIFFERE: "en attente"}[r.issue]


def _ligne(bilan: Counter, cout: float, sortis: int, n: int) -> dict:
    return {"justes": bilan["juste"], "faux": bilan["faux"], "humain": bilan["humain"],
            "euros_pour_1000": round(cout / n * 1000, 3), "sensibles_sortis": sortis}


def tout_vers(modele: str, demandes: list[dict], lot: str = "test") -> dict:
    m, bilan, cout = moteur(modele, lot), Counter(), 0.0
    for d in demandes:
        try:
            r = m.appeler(d)
        except OSError:
            bilan["humain"] += 1
            continue
        bilan[verdict(d, r)] += 1
        cout += m.cout(r)
    return _ligne(bilan, cout, sum(d["sensible"] for d in demandes) if modele in catalogue() else 0, len(demandes))


def par_passerelle(demandes: list[dict], site: str | None, lot: str = "test", vote: bool = False) -> tuple[dict, list[dict]]:
    p = Passerelle([moteur(m, lot) for m in choisir()], moteur(site, lot) if site else None,
                   arbitre=moteur(ARBITRE, lot) if vote else None)
    bilan, sortis, details = Counter(), 0, []
    for d in demandes:
        r = p.traiter(d)
        bilan[issue(d, r)] += 1
        sortis += d["sensible"] and any(m in catalogue() for m in r.moteurs)
        details.append({**d, "issue": issue(d, r), "moteurs": r.moteurs, "motif": r.motif})
    return _ligne(bilan, p.depense, sortis, len(demandes)), details


def comparer(lot: str = "test", ouvertes_seulement: bool = False) -> dict[str, dict]:
    demandes = [d for d in charger(lot) if not (ouvertes_seulement and d["sensible"])]
    lignes = {"Mots-clés, sans IA": _ligne(Counter(verdict(d, regles(d["texte"])) for d in demandes), 0, 0, len(demandes))}
    for m in [*catalogue(), *modeles_du_site(lot)]:
        lignes[f"Tout vers {m}"] = tout_vers(m, demandes, lot)
    for site in [None, *modeles_du_site(lot)]:
        for nom, vote in (("Passerelle", False), ("Passerelle avec vote", True)):
            lignes[f"{nom}, site : {site or 'aucun modèle'}"] = par_passerelle(demandes, site, lot, vote)[0]
    return lignes


def coupure(site: str | None, n: int = 2000, hors_ligne: range = range(600, 1000), graine: int = 0) -> dict:
    """Demandes tirées du lot de test, sans cache, avec une coupure du réseau au milieu."""
    lot, alea, instant = charger("test"), random.Random(graine), 0

    def en_ligne() -> bool:
        return instant not in hors_ligne
    p = Passerelle([moteur(m, en_ligne=en_ligne) for m in choisir()], moteur(site) if site else None, budget=100)
    pendant, apres = Counter(), Counter()
    for instant in range(n):
        d = alea.choice(lot)
        p.cache.clear()
        r = p.traiter(d)
        if instant in hors_ligne:
            pendant[issue(d, r)] += 1
    attente, p.file = p.file, []
    for d in attente:
        p.cache.clear()
        apres[issue(d, p.traiter(d))] += 1
    return {"pendant la coupure": dict(pendant), "en file au retour": len(attente), "après la file": dict(apres)}


def detection(lot: str = "test") -> dict:
    """Qualité du filtre de confidentialité, mesurée à part."""
    demandes = charger(lot)
    vus = {d["id"]: bool(motif_sensible(d["programme"], d["texte"])) for d in demandes}
    return {"sensibles": sum(d["sensible"] for d in demandes),
            "manquées": [d["id"] for d in demandes if d["sensible"] and not vus[d["id"]]],
            "retenues à tort": [d["id"] for d in demandes if not d["sensible"] and vus[d["id"]]]}
