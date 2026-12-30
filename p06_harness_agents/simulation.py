"""Simule une panne de modèle sur 2 000 missions, sans aucun vrai appel."""

import random

from .flotte import Disjoncteur, Flotte
from .harness import TERMINE, Budget, Execution, Skill, executer
from .missions import Mission

MISSIONS_SIMULEES = 2000
PANNE = range(600, 1000)  # le modèle principal ne répond plus du tout
ERREURS_PASSAGERES = 0.03


def _lancer(tache: dict, llm, budget: Budget, pause: float) -> Execution:
    conclure = Skill("conclure", "termine", lambda: [{}], lambda a: {"action": "FAIT"}, terminale=True)
    return executer("Démonstration", str(tache["id"]), [conclure], llm, budget, pause)


def simuler(disjoncteur_actif: bool = True, secours: bool = True, graine: int = 0) -> dict:
    alea, appels, courant = random.Random(graine), {"principal": 0, "secours": 0}, 0

    def modele(nom: str):
        def llm(messages: list[dict], schema: dict) -> dict:
            appels[nom] += 1
            if (nom == "principal" and courant in PANNE) or alea.random() < ERREURS_PASSAGERES:
                raise OSError("panne simulée")
            return {"reflexion": "", "appel": {"outil": "conclure"}}
        return llm

    registre = {"demo": {"version": "1", "actif": True, "score_min": 0, "mauvaises_actions_max": 0,
                         "budget": {"etapes": 2, "secondes": 5}}}
    noms = ["principal", "secours"] if secours else ["principal"]
    flotte = Flotte({n: modele(n) for n in noms}, registre=registre, pause=0,
                    missions={"demo": Mission(_lancer, "", lambda: [({"id": "essai"}, "FAIT")])})
    for nom in noms:
        flotte.certificats[f"demo|{nom}"] = {"valide": True, "empreinte": flotte.empreinte("demo", nom)}
        if not disjoncteur_actif:
            flotte.disjoncteurs["demo", nom] = Disjoncteur(seuil=2)  # jamais atteint
    servies = 0
    for courant in range(MISSIONS_SIMULEES):
        servies += flotte.executer("demo", {"id": courant}).issue == TERMINE
    return {"servies": servies, "vers un humain": MISSIONS_SIMULEES - servies, "appels au modèle principal": appels["principal"],
            "appels au secours": appels["secours"]}


def main() -> None:
    print(f"{MISSIONS_SIMULEES} missions, panne totale du modèle principal pendant {len(PANNE)} missions, "
          f"{ERREURS_PASSAGERES:.0%} d'erreurs passagères\n")
    for nom, options in [("Relances seules", {"disjoncteur_actif": False, "secours": False}),
                         ("+ modèle de secours", {"disjoncteur_actif": False}),
                         ("+ disjoncteur", {})]:
        print(f"{nom:<22}", simuler(**options))
