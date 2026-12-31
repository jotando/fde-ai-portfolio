"""Le catalogue, les stocks et les délais. Aucun modèle ici : tout ce qui est promis au client vient de ce fichier."""

import tomllib
from dataclasses import dataclass, field, fields, replace
from datetime import date, timedelta
from pathlib import Path

DONNEES = Path(__file__).parent / "donnees"
CARTE = tomllib.loads((DONNEES / "catalogue.toml").read_text(encoding="utf-8"))
PRODUITS: dict[str, dict] = CARTE["produits"]
AUJOURDHUI: date = CARTE["aujourdhui"]
VILLES = CARTE["france"] + CARTE["etranger"]
CATEGORIES = sorted({p["categorie"] for p in PRODUITS.values()})
COULEURS = sorted({p["couleur"] for p in PRODUITS.values()})
MATIERES = sorted({p["matiere"] for p in PRODUITS.values()})
TAILLES = sorted({t for p in PRODUITS.values() for ts in p["stock"].values() for t in ts if t != "U"}, key=int)


@dataclass(frozen=True)
class Criteres:
    """Ce que le client exige. Vide ou None : pas d'exigence."""
    categorie: str | None = None
    couleurs: list[str] = field(default_factory=list)
    matieres: list[str] = field(default_factory=list)
    exclues: list[str] = field(default_factory=list)
    budget_max: int | None = None
    taille: str | None = None
    ville: str | None = None
    date_limite: str | None = None


def jours(depuis: str, vers: str) -> int:
    if depuis == vers:
        return 0
    memes_regles = depuis in CARTE["france"] and vers in CARTE["france"]
    return CARTE["jours_transfert_france" if memes_regles else "jours_transfert_etranger"]


def disponibilites(ref: str, ville: str, taille: str | None = None) -> list[tuple[date, str]]:
    """Dates de retrait possibles dans la ville, avec la boutique d'origine, de la plus proche à la plus lointaine."""
    return sorted((AUJOURDHUI + timedelta(jours(origine, ville)), origine)
                  for origine, tailles in PRODUITS[ref]["stock"].items() if taille is None or taille in tailles)


def convient(ref: str, c: Criteres) -> bool:
    p = PRODUITS[ref]
    if (c.categorie and p["categorie"] != c.categorie
            or c.couleurs and p["couleur"] not in c.couleurs
            or c.matieres and p["matiere"] not in c.matieres
            or p["matiere"] in c.exclues
            or c.budget_max is not None and p["prix"] > c.budget_max):
        return False
    dispo = [d for v in ([c.ville] if c.ville else VILLES) for d, _ in disponibilites(ref, v, c.taille)]
    return bool(dispo) and (c.date_limite is None or min(dispo) <= date.fromisoformat(c.date_limite))


def chercher(c: Criteres) -> list[str]:
    return sorted((r for r in PRODUITS if convient(r, c)), key=lambda r: (PRODUITS[r]["prix"], r))


def compromis(c: Criteres) -> dict[str, list[str]]:
    """Rien ne convient ? On lève une seule exigence à la fois, pour que le client choisisse à quoi renoncer."""
    vide = Criteres()
    essais = {f.name: chercher(replace(c, **{f.name: getattr(vide, f.name)}))
              for f in fields(c) if f.name not in ("categorie", "taille", "ville") and getattr(c, f.name)}
    return {nom: refs for nom, refs in essais.items() if refs}


def fiche(ref: str) -> str:
    p = PRODUITS[ref]
    return f"{ref} {p['nom']}, {p['categorie']}, {p['couleur']}, {p['matiere']}, {p['prix']} €"
