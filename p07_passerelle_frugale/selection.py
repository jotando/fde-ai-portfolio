"""Choisit les modèles par la mesure : le moins cher parmi ceux qui passent le seuil de qualité."""

import json
import tomllib
from collections.abc import Callable
from pathlib import Path

from .passerelle import Moteur
from .tri import charger

ICI = Path(__file__).parent
REPONSES = ICI / "donnees" / "reponses"
SEUIL = 0.90


def catalogue() -> dict[str, dict]:
    return tomllib.loads((ICI / "catalogue.toml").read_text(encoding="utf-8"))["modeles"]


def fichier(modele: str, lot: str) -> Path:
    return REPONSES / f"{lot}_{modele.replace(':', '-').replace('/', '-')}.json"


def moteur(modele: str, lot: str = "test", en_ligne: Callable[[], bool] = lambda: True) -> Moteur:
    """Rejoue les réponses enregistrées. Une réponse absente ou une coupure se comporte comme une panne."""
    archive = {r["id"]: r for r in json.loads(fichier(modele, lot).read_text(encoding="utf-8"))}
    tarif = catalogue().get(modele, {})

    def appeler(demande: dict) -> dict:
        r = archive[demande["id"]]
        if not en_ligne() or "service" not in r:
            raise OSError("indisponible")
        return r
    return Moteur(modele, appeler, tarif.get("entree", 0), tarif.get("sortie", 0))


def verdict(d: dict, r: dict) -> str:
    return "juste" if (r["service"], r["arret"]) == (d["service"], d["arret"]) else "faux"


def noter(modele: str, lot: str = "mise_au_point") -> dict:
    """Part de bonnes réponses et coût réel pour 1 000 demandes, tokens de réflexion compris."""
    m, demandes, justes, cout = moteur(modele, lot), charger(lot), 0, 0.0
    for d in demandes:
        try:
            r = m.appeler(d)
        except OSError:
            continue
        justes += verdict(d, r) == "juste"
        cout += m.cout(r)
    return {"modele": modele, "score": justes / len(demandes), "euros_pour_1000": cout / len(demandes) * 1000}


def choisir(retires: tuple[str, ...] = (), seuil: float = SEUIL) -> list[str]:
    """Modèles hébergés admis, du moins cher au plus cher. Décidé sur la mise au point, jamais sur le test."""
    notes = [noter(m) for m in catalogue() if m not in retires and fichier(m, "mise_au_point").exists()]
    return [n["modele"] for n in sorted(notes, key=lambda n: n["euros_pour_1000"]) if n["score"] >= seuil]


def modeles_du_site(lot: str = "test") -> list[str]:
    """Modèles enregistrés sans tarif au catalogue : ils tournent sur le site."""
    connus = {fichier(m, lot).stem for m in catalogue()}
    return sorted(p.stem.removeprefix(f"{lot}_") for p in REPONSES.glob(f"{lot}_*.json") if p.stem not in connus)
