"""Quatre façons de conseiller le même client. Chacune rend une référence, ou None si rien ne convient."""

import re
from dataclasses import asdict
from datetime import date, timedelta

from commun.llm import LLM

from .boutique import (
    AUJOURDHUI,
    CARTE,
    CATEGORIES,
    COULEURS,
    MATIERES,
    PRODUITS,
    TAILLES,
    VILLES,
    Criteres,
    chercher,
    disponibilites,
    fiche,
)

ETAPES_MAX = 12
SEMAINE = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def nullable(genre: str) -> dict:
    return {"type": [genre, "null"]}


def choix(valeurs: list[str]) -> dict:
    return {"type": ["string", "null"], "enum": [*valeurs, None]}


def liste(valeurs: list[str]) -> dict:
    return {"type": "array", "items": {"type": "string", "enum": valeurs}}


def objet(**champs: dict) -> dict:
    return {"type": "object", "properties": champs, "required": sorted(champs), "additionalProperties": False}


def jours_a_venir() -> list[date]:
    return [AUJOURDHUI + timedelta(i) for i in range(22)]


def calendrier() -> str:
    """Un modèle compte mal les jours : on lui donne le calendrier."""
    return f"Aujourd'hui : {SEMAINE[AUJOURDHUI.weekday()]} {AUJOURDHUI}. Calendrier : " + ", ".join(
        f"{SEMAINE[d.weekday()]} {d}" for d in jours_a_venir())


# 1. Sans IA : un formulaire rempli par mots-clés ---------------------------------------------------------------------
MOTS = {"sac": "sac", "foulard": "foulard", "ceinture": "ceinture", "chaussures": "chaussures", "escarpins": "chaussures"}


def par_mots_cles(client: list[str], llm: LLM | None = None) -> str | None:
    texte = " ".join(client).lower()
    budgets = [int(re.sub(r"\s", "", m)) for m in re.findall(r"(\d[\d ]*\d) ?(?:€|euros)", texte)]
    tailles = re.findall(r"\b(3[7-9]|4[0-4]|8[05]|9[05]|100)\b(?! ?(?:€|euros|%))", texte)
    limite = None
    for i in range(7):
        jour = AUJOURDHUI + timedelta(i)
        if SEMAINE[jour.weekday()] in texte:
            limite = jour
    if re.search(r"aujourd'hui|ce soir|cet après-midi", texte):
        limite = AUJOURDHUI
    elif "demain" in texte:
        limite = AUJOURDHUI + timedelta(1)
    refs = chercher(Criteres(
        categorie=next((c for m, c in MOTS.items() if m in texte), None),
        couleurs=[c for c in COULEURS if c[:5] in texte],
        matieres=[m for m in MATIERES if m in texte],
        budget_max=budgets[-1] if budgets else None,
        taille=tailles[-1] if tailles else None,
        ville=next((v for v in VILLES if v.lower() in texte), None),
        date_limite=limite and limite.isoformat()))
    return refs[0] if refs else None


# 2. Tout donner au modèle --------------------------------------------------------------------------------------------
def tout_donner(client: list[str], llm: LLM) -> str | None:
    lignes = [f"{fiche(r)}, stock : " + " ; ".join(
        b if t == ["U"] else f"{b} ({', '.join(t)})" for b, t in p["stock"].items()) for r, p in PRODUITS.items()]
    consigne = (
        "Tu conseilles les clients d'une maison de luxe. Propose UN produit qui respecte toutes les exigences du client, "
        "ou null si aucun ne convient. Une simple préférence n'est pas une exigence. Les prix ne se négocient pas.\n"
        f"{calendrier()}\n"
        f"Retrait le jour même si le produit est dans la boutique demandée. Transfert entre {', '.join(CARTE['france'])} : "
        f"{CARTE['jours_transfert_france']} jours. Tout autre transfert : {CARTE['jours_transfert_etranger']} jours.\n"
        "Catalogue :\n" + "\n".join(lignes))
    schema = objet(analyse={"type": "string"}, ref=choix(list(PRODUITS)))
    return llm([{"role": "system", "content": consigne}, {"role": "user", "content": "\n".join(client)}], schema)["ref"]


# 3. Un agent avec des outils -----------------------------------------------------------------------------------------
def agent(client: list[str], llm: LLM) -> str | None:
    consigne = (
        "Tu conseilles les clients d'une maison de luxe. Trouve UN produit qui respecte toutes les exigences du client. "
        "Une simple préférence n'est pas une exigence. Les prix ne se négocient pas.\n"
        f"{calendrier()}\n"
        "À chaque étape, choisis une action : « chercher » liste les produits d'une catégorie ; « retrait » donne les dates de "
        "retrait d'un produit dans une ville, par taille ; « conclure » donne la référence choisie, ou null si rien ne convient.")
    messages = [{"role": "system", "content": consigne}, {"role": "user", "content": "\n".join(client)}]
    ref = {"type": "string", "enum": list(PRODUITS)}
    schema = {"anyOf": [
        objet(action={"type": "string", "enum": ["chercher"]}, categorie={"type": "string", "enum": CATEGORIES}),
        objet(action={"type": "string", "enum": ["retrait"]}, ref=ref, ville={"type": "string", "enum": VILLES}),
        objet(action={"type": "string", "enum": ["conclure"]}, analyse={"type": "string"},
              ref=choix(list(PRODUITS)))]}
    for _ in range(ETAPES_MAX):
        reponse = llm(messages, schema)
        if reponse["action"] == "conclure":
            return reponse["ref"]
        if reponse["action"] == "chercher":
            retour = "\n".join(fiche(r) for r, p in PRODUITS.items() if p["categorie"] == reponse["categorie"])
        else:
            tailles = sorted({t for ts in PRODUITS[reponse["ref"]]["stock"].values() for t in ts})
            retour = "\n".join(
                f"{reponse['ref']} à {reponse['ville']}, " + ("taille unique" if t == "U" else f"taille {t}")
                + f" : à partir du {disponibilites(reponse['ref'], reponse['ville'], t)[0][0]}" for t in tailles)
        messages += [{"role": "assistant", "content": str(reponse)}, {"role": "user", "content": f"Résultat :\n{retour}"}]
    return None


# 4. Le modèle comprend, le code cherche ------------------------------------------------------------------------------
def comprendre(client: list[str], llm: LLM) -> Criteres:
    """Tient à jour une fiche d'exigences, message après message. C'est l'état de la conversation."""
    consigne = (
        "Tu tiens la fiche des exigences d'un client. À chaque message, rends la fiche complète mise à jour : garde ce qui reste "
        "vrai, change ce que le client change. Vide ou null veut dire : pas d'exigence.\n"
        "- couleurs_souhaitees : simple préférence, le client accepterait autre chose (« j'aimerais du bleu, sans plus »).\n"
        "- couleurs : couleurs exigées. « Finalement, plutôt en bleu » change d'avis : c'est la nouvelle exigence.\n"
        "- taille : pointure ou taille de ceinture. « Une ceinture en 95 » : taille 95, ce n'est pas un prix.\n"
        "- matieres : matières exigées. « Tout sauf X », pour une couleur ou une matière : liste toutes les autres.\n"
        "- exclues : matières refusées, dites ou évidentes d'après la demande.\n"
        "- budget_max : ce que le client paiera au plus, sans tenir compte d'une remise.\n"
        "- date_limite : dernier jour de retrait possible.\n"
        f"{calendrier()}")
    # Des choix fermés partout : pas de date impossible, pas de texte sans fin. La taille est un nombre dans le schéma :
    # avec une taille en texte, un des modèles voulait écrire 42 sans guillemets et ne finissait jamais sa réponse.
    schema = objet(
        budget_max=nullable("integer"), categorie=choix(CATEGORIES),
        couleurs=liste(COULEURS), couleurs_souhaitees=liste(COULEURS),
        date_limite=choix([str(d) for d in jours_a_venir()]), exclues=liste(MATIERES), matieres=liste(MATIERES),
        taille={"type": ["integer", "null"], "enum": [*map(int, TAILLES), None]}, ville=choix(VILLES))
    fiche_client = Criteres()
    for message in client:
        r = llm([{"role": "system", "content": consigne},
                 {"role": "user", "content": f"Fiche actuelle : {asdict(fiche_client)}\nMessage du client : {message}"}], schema)
        r["taille"] = r["taille"] and str(r["taille"])
        fiche_client = Criteres(**{nom: valeur for nom, valeur in r.items() if nom != "couleurs_souhaitees"})
    return fiche_client


def comprendre_puis_chercher(client: list[str], llm: LLM) -> str | None:
    refs = chercher(comprendre(client, llm))
    return refs[0] if refs else None


CONSEILLERS = {"mots-clés": par_mots_cles, "tout donner": tout_donner, "agent": agent, "fiche + code": comprendre_puis_chercher}
