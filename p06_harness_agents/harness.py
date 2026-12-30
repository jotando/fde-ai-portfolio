"""Boucle d'exécution générique : elle sait borner, relancer et tracer n'importe quel agent.

Idée centrale : à chaque étape, le modèle ne voit que les appels utiles et permis à cet instant.
Une lecture déjà faite, un identifiant inconnu ou une action interdite ne sont pas proposés.
"""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from commun.llm import LLM

TERMINE, ESCALADE, ERREUR = "TERMINE", "ESCALADE", "ERREUR"
PANNES = (OSError, TimeoutError, json.JSONDecodeError, KeyError, IndexError)


@dataclass(frozen=True)
class Skill:
    """Une capacité. `options` donne les arguments possibles maintenant ; vide = indisponible."""

    nom: str
    description: str
    options: Callable[[], list[dict]]
    executer: Callable[[dict], object]
    terminale: bool = False
    # Contre-lecture d'une conclusion : retourne une objection, ou None si tout concorde.
    verifier: Callable[[dict, LLM], str | None] | None = None


@dataclass(frozen=True)
class Budget:
    etapes: int = 10
    secondes: float = 600
    repetitions: int = 2  # appels identiques tolérés avant d'arrêter


@dataclass
class Execution:
    issue: str
    resultat: dict = field(default_factory=dict)
    motif: str = ""
    etapes: int = 0
    relances: int = 0
    secondes: float = 0.0
    trace: list[dict] = field(default_factory=list)


class ModeleIndisponible(Exception):
    """Le modèle ne répond pas correctement malgré les relances."""


def relancer(llm: LLM, essais: int = 3, pause: float = 1.0, compteur: Callable[[], None] = lambda: None) -> LLM:
    """Relance un appel en panne passagère, en attendant deux fois plus longtemps à chaque fois."""

    def appel(messages: list[dict], schema: dict) -> dict:
        for essai in range(essais):
            try:
                return llm(messages, schema)
            except PANNES as panne:
                if essai == essais - 1:
                    raise ModeleIndisponible(type(panne).__name__) from panne
                compteur()
                time.sleep(pause * 2**essai)
        raise AssertionError("inaccessible")

    return appel


def schema_etape(skills: list[Skill]) -> dict:
    """Décrit exactement les appels possibles à cette étape."""
    appels = [
        {"type": "object", "additionalProperties": False, "required": ["outil", *arguments],
         "properties": {"outil": {"type": "string", "enum": [s.nom]}, **arguments}}
        for s in skills for arguments in s.options()
    ]
    return {"type": "object", "additionalProperties": False, "required": ["reflexion", "appel"],
            "properties": {"reflexion": {"type": "string"}, "appel": {"anyOf": appels}}}


def executer(consigne: str, demande: str, skills: list[Skill], llm: LLM,
             budget: Budget = Budget(), pause: float = 1.0) -> Execution:
    """Fait avancer l'agent jusqu'à un résultat, une escalade ou une panne."""
    ex = Execution(ESCALADE)
    debut = time.perf_counter()

    def compter() -> None:
        ex.relances += 1

    def finir(issue: str, motif: str = "", resultat: dict | None = None) -> Execution:
        ex.issue, ex.motif, ex.resultat = issue, motif, resultat or {}
        ex.secondes = time.perf_counter() - debut
        return ex

    llm_sur = relancer(llm, pause=pause, compteur=compter)
    par_nom = {s.nom: s for s in skills}
    aide = "\n".join(f"- {s.nom} : {s.description}" for s in skills)
    fil = [{"role": "system", "content": f"{consigne}\n\nOutils :\n{aide}"}, {"role": "user", "content": demande}]
    vus: dict[str, int] = {}

    for ex.etapes in range(1, budget.etapes + 1):
        if time.perf_counter() - debut > budget.secondes:
            return finir(ESCALADE, "budget de temps dépassé")
        disponibles = [s for s in skills if s.options()]
        try:
            choix = llm_sur(fil, schema_etape(disponibles))
            appel = choix["appel"]
            skill = par_nom[appel["outil"]]
        except ModeleIndisponible as panne:
            return finir(ERREUR, f"modèle indisponible ({panne})")
        except (KeyError, TypeError):
            return finir(ERREUR, "réponse hors schéma")

        arguments = {k: v for k, v in appel.items() if k != "outil"}
        cle = json.dumps(appel, sort_keys=True, ensure_ascii=False)
        vus[cle] = vus.get(cle, 0) + 1
        if vus[cle] > budget.repetitions:
            return finir(ESCALADE, f"boucle détectée sur {skill.nom}")
        # Tous les fournisseurs n'appliquent pas le schéma : on revérifie toujours ici.
        if not any(_conforme(arguments, option) for option in skill.options()):
            observation: object = "Appel refusé : arguments non permis à cette étape."
        elif skill.terminale:
            try:
                objection = skill.verifier(arguments, llm_sur) if skill.verifier else None
            except ModeleIndisponible as panne:
                return finir(ERREUR, f"modèle indisponible ({panne})")
            ex.trace.append({"etape": ex.etapes, **choix, "observation": objection or "conclusion acceptée"})
            if objection:
                return finir(ESCALADE, objection)
            return finir(TERMINE, resultat=skill.executer(arguments))
        else:
            observation = skill.executer(arguments)
        ex.trace.append({"etape": ex.etapes, **choix, "observation": observation})
        fil += [{"role": "assistant", "content": json.dumps(choix, ensure_ascii=False)},
                {"role": "user", "content": f"Résultat : {observation}"}]
    return finir(ESCALADE, f"budget de {budget.etapes} étapes épuisé")


def _conforme(arguments: dict, option: dict) -> bool:
    return arguments.keys() == option.keys() and all(
        isinstance(arguments[nom], str) and arguments[nom] in regle.get("enum", [arguments[nom]])
        for nom, regle in option.items())
