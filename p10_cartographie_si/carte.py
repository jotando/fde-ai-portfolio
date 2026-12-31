"""La carte du SI : la mesurer, la contrôler, et répondre à « que se passe-t-il si… ? ». Aucune IA ici."""

import tomllib
from collections import deque
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DONNEES = Path(__file__).parent / "donnees"
FRAICHEUR = 365  # au-delà, une fiche est considérée comme périmée
DIRECTS = ("fichier", "base")


@dataclass(frozen=True)
class Application:
    code: str
    nom: str
    processus: str
    responsable: str
    criticite: int
    verifie: date
    alias: tuple[str, ...]


@dataclass(frozen=True)
class Flux:
    de: str
    vers: str
    donnee: str
    mode: str


@dataclass(frozen=True)
class Carte:
    applications: dict[str, Application]
    flux: tuple[Flux, ...]
    references: dict[str, list[str]]


def charger(fichier: Path = DONNEES / "carte.toml") -> Carte:
    brut = tomllib.loads(fichier.read_text(encoding="utf-8"))
    applications = {c: Application(c, **{**a, "alias": tuple(a["alias"])}) for c, a in brut["applications"].items()}
    flux = tuple(Flux(**f) for f in brut["flux"])
    inconnues = {x for f in flux for x in (f.de, f.vers)} - set(applications)
    if inconnues:
        raise ValueError(f"Flux vers une application absente : {sorted(inconnues)}")
    return Carte(applications, flux, brut["references"])


def indicateurs(carte: Carte, aujourdhui: date) -> dict[str, float]:
    a = list(carte.applications.values())
    return {
        "applications": len(a),
        "flux": len(carte.flux),
        "complétude": sum(bool(x.responsable) for x in a) / len(a),
        "fraîcheur": sum((aujourdhui - x.verifie).days <= FRAICHEUR for x in a) / len(a),
        "flux par le socle": sum(f.mode not in DIRECTS for f in carte.flux) / len(carte.flux),
    }


def ecarts(carte: Carte, aujourdhui: date) -> list[tuple[str, str, str]]:
    """(règle, objet, explication) pour chaque écart aux principes d'urbanisation, le plus grave d'abord."""
    a, trouves = carte.applications, []
    for f in carte.flux:
        if f.mode == "base":
            trouves.append(("Accès direct à une base", f"{f.de} → {f.vers}",
                            "Une évolution de l'une peut casser l'autre sans prévenir : passer par une API."))
    for donnee, maitres in carte.references.items():
        if len(maitres) > 1:
            trouves.append(("Deux maîtres pour une donnée", donnee, f"{' et '.join(maitres)} font foi : en choisir un."))
    for f in carte.flux:
        if f.mode == "fichier" and max(a[f.de].criticite, a[f.vers].criticite) == 3:
            trouves.append(("Fichier sur un maillon vital", f"{f.de} → {f.vers}",
                            "Un fichier absent ou en retard ne se voit pas : prévoir un contrôle ou une API."))
    trouves += [("Sans responsable", x.code, "Personne ne valide ses évolutions.") for x in a.values() if not x.responsable]
    trouves += [("Fiche périmée", x.code, f"Dernière relecture le {x.verifie:%d/%m/%Y}.")
                for x in a.values() if (aujourdhui - x.verifie).days > FRAICHEUR]
    return trouves


def impact(carte: Carte, code: str) -> dict[str, list[str]]:
    """Applications touchées si « code » s'arrête, avec le chemin qui y mène."""
    if code not in carte.applications:
        raise KeyError(code)
    chemins, a_voir = {code: [code]}, deque([code])
    while a_voir:
        courant = a_voir.popleft()
        for f in carte.flux:
            if f.de == courant and f.vers not in chemins:
                chemins[f.vers] = [*chemins[courant], f.vers]
                a_voir.append(f.vers)
    del chemins[code]
    return dict(sorted(chemins.items(), key=lambda c: (len(c[1]), -carte.applications[c[0]].criticite, c[0])))


def mermaid(carte: Carte) -> str:
    """Vue applicative, regroupée par processus. Les liens directs entre bases sont en pointillés."""
    lignes, groupes = ["flowchart LR"], {}
    for x in carte.applications.values():
        groupes.setdefault(x.processus, []).append(x)
    for i, (processus, membres) in enumerate(groupes.items()):
        lignes += [f'    subgraph P{i}["{processus}"]', *(f'        {x.code}["{x.nom}"]' for x in membres), "    end"]
    lignes += [f'    {f.de} {"-.->" if f.mode == "base" else "-->"}|"{f.donnee}"| {f.vers}' for f in carte.flux]
    return "\n".join(lignes)
