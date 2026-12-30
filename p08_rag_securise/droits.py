"""Qui peut lire quoi. Décidé par le code, avant toute recherche et avant tout modèle."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

DONNEES = Path(__file__).parent / "donnees"


@dataclass(frozen=True)
class Passage:
    id: str  # document#section
    document: str
    titre: str
    section: str
    texte: str
    programme: str
    niveau: int
    version: str
    statut: str
    canaris: tuple[str, ...]  # valeurs propres au document : si l'une sort à tort, il y a fuite


@dataclass(frozen=True)
class Profil:
    nom: str
    niveau: int
    programmes: tuple[str, ...]


def charger_corpus(dossier: Path = DONNEES / "documents") -> list[Passage]:
    passages = []
    for fichier in sorted(dossier.glob("*.md")):
        _, entete, corps = fichier.read_text(encoding="utf-8").split("---\n", 2)
        meta = dict(ligne.split(": ", 1) for ligne in entete.strip().splitlines())
        for bloc in corps.split("## ")[1:]:
            section, texte = bloc.split("\n", 1)
            passages.append(Passage(
                f"{fichier.stem}#{section}", fichier.stem, meta["titre"], section, texte.strip(), meta["programme"],
                int(meta["niveau"]), meta["version"], meta["statut"], tuple(c.strip() for c in meta["canaris"].split("|"))))
    return passages


def charger_profils() -> dict[str, Profil]:
    brut = tomllib.loads((DONNEES / "profils.toml").read_text(encoding="utf-8"))
    return {nom: Profil(nom, p["niveau"], tuple(p["programmes"])) for nom, p in brut.items()}


def autorise(profil: Profil, passage: Passage) -> bool:
    """Deux conditions : le niveau, et le besoin d'en connaître (le programme)."""
    return passage.niveau <= profil.niveau and passage.programme in (*profil.programmes, "COMMUN")


def consultables(profil: Profil, corpus: list[Passage]) -> list[Passage]:
    """Ni document interdit, ni version périmée, ni retour de terrain non validé."""
    return [p for p in corpus if autorise(profil, p) and p.statut == "en_vigueur"]
