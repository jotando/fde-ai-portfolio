"""Lire un avis : de quoi parle-t-il, et le client est-il satisfait du produit ?"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from commun.llm import LLM

DONNEES = Path(__file__).parent / "donnees"
THEMES = {
    "gout": "goût, texture, fraîcheur",
    "prix": "prix, promotion, quantité pour le prix",
    "emballage": "paquet, ouverture, plastique, recyclage",
    "composition": "ingrédients, allergènes, origine, valeurs nutritives",
    "livraison": "commande, transport, facturation, vendeur : ne dit rien du produit lui-même",
}
# Les mots imposés comptent. Avec « favorable / défavorable », un des modèles écrivait une analyse juste (« ses enfants adorent »)
# puis « défavorable » sur presque tous les avis positifs. Avec « positive / négative », l'erreur disparaît.
SCHEMA = {
    "type": "object",
    "properties": {"analyse": {"type": "string"}, "opinion": {"type": "string", "enum": ["positive", "négative"]},
                   "theme": {"type": "string", "enum": list(THEMES)}},
    "required": ["analyse", "opinion", "theme"],
    "additionalProperties": False,
}
CONSIGNE = (
    "Tu lis un avis de consommateur sur des biscuits. Analyse en une courte phrase ce que le client veut dire, "
    "puis donne son opinion (positive ou négative) et le thème principal. La plupart des avis sont sincères, quelques-uns sont ironiques.\nThèmes :\n"
    + "\n".join(f"- {t} : {d}" for t, d in THEMES.items()))
MOTS = {
    "livraison": ("livr", "colis", "command", "carton", "transport"),
    "prix": ("prix", "cher", "euro", "tarif", "argent", "budget"),
    "emballage": ("sachet", "paquet", "boîte", "emballage", "plastique", "recycl"),
    "composition": ("ingrédient", "sucre", "additif", "huile", "recette", "bio", "étiquette", "allergi"),
}
NEGATIFS = ("trop", "aucun", "jamais", "impossible", "pas ", "rance", "retard", "sans ", "ne ", "moins")


def par_modele(texte: str, llm: LLM) -> dict:
    r = llm([{"role": "system", "content": CONSIGNE}, {"role": "user", "content": texte}], SCHEMA)
    return {"theme": r["theme"], "satisfait": r["opinion"] == "positive"}


def par_mots_cles(texte: str) -> dict:
    bas = texte.lower()
    return {"theme": next((t for t, mots in MOTS.items() if any(m in bas for m in mots)), "gout"),
            "satisfait": not any(m in bas for m in NEGATIFS)}


def charger(lot: str) -> list[dict]:
    return json.loads((DONNEES / f"{lot}.json").read_text(encoding="utf-8"))


def lire(avis: list[dict], llm: LLM, parallele: int = 6) -> dict[str, dict]:
    with ThreadPoolExecutor(parallele) as groupe:
        return dict(zip((a["id"] for a in avis), groupe.map(lambda a: par_modele(a["texte"], llm), avis), strict=True))
