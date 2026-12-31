"""uv run python -m p15_avis_marques [avis par marque]       compare les méthodes, avec les lectures enregistrées
uv run python -m p15_avis_marques lire [test|mise_au_point]  relit les avis avec le modèle de LLM_MODEL"""

import json
import sys

from commun.llm import appeler_mesure, modele

from .arbitrage import derniere, etoiles, mesurer_brut, mesurer_corrige, par_lecture
from .lecture import DONNEES, charger, lire, par_mots_cles
from .marche import MARQUES, tirer

FICHIER = DONNEES / "lectures.json"


def scores(avis: list[dict], lectures: dict[str, dict]) -> str:
    n = len(avis)
    satisfait = sum(lectures[a["id"]]["satisfait"] == a["satisfait"] for a in avis)
    theme = sum(lectures[a["id"]]["theme"] == a["theme"] for a in avis)
    sujet = sum((lectures[a["id"]]["theme"] == "livraison") == (a["theme"] == "livraison") for a in avis)
    return f"satisfaction {satisfait}/{n}, thème {theme}/{n}, produit ou transport {sujet}/{n}"


def lire_avec_modele(lot: str) -> None:
    avis = charger(lot)
    lectures = lire(avis, lambda m, s: appeler_mesure(m, s, longueur=4000)[0])
    print(f"{modele()} : {scores(avis, lectures)}")
    for a in avis:
        r = lectures[a["id"]]
        if (r["satisfait"], r["theme"]) != (a["satisfait"], a["theme"]):
            print(f"  {a['texte']} -> {r['theme']}, {'satisfait' if r['satisfait'] else 'mécontent'} (attendu {a['theme']})")
    if lot == "test":
        tout = json.loads(FICHIER.read_text(encoding="utf-8")) if FICHIER.exists() else {}
        tout[modele().split("/")[-1]] = lectures
        FICHIER.write_text(json.dumps(tout, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")


def comparer(par_marque: int = 400, tirages: range = range(1000, 2000)) -> None:
    avis = charger("test")
    lectures = {"mots-clés": {a["id"]: par_mots_cles(a["texte"]) for a in avis},
                **json.loads(FICHIER.read_text(encoding="utf-8"))}
    for nom, r in lectures.items():
        print(f"{nom:40} {scores(avis, r)}")
    methodes = {"étoiles, moyenne brute": (etoiles, mesurer_brut, 0), "étoiles, corrigées": (etoiles, mesurer_corrige, 0)}
    for nom, r in lectures.items():
        court = nom[:14]
        methodes |= {f"{court}, brut": (par_lecture(r, ecarter=False), mesurer_brut, 0),
                     f"{court}, corrigé": (par_lecture(r), mesurer_corrige, 0),
                     f"{court}, corrigé et prudent": (par_lecture(r), mesurer_corrige, 1.64)}
    verite = {a["id"]: a for a in avis}
    methodes |= {"lecture parfaite, corrigé": (par_lecture(verite), mesurer_corrige, 0),
                 "lecture parfaite, corrigé et prudent": (par_lecture(verite), mesurer_corrige, 1.64)}
    compte = {m: {"juste": 0, "fausse": 0, "attendre": 0, "perte": 0.0} for m in methodes}
    for graine in tirages:
        marche = tirer(graine, avis, par_marque)
        vraie = min(MARQUES, key=marche.vraie.get)
        for m, (lecteur, mesurer, prudence) in methodes.items():
            choix = derniere(marche, lecteur, mesurer, prudence)
            compte[m]["juste" if choix == vraie else "attendre" if choix is None else "fausse"] += 1
            if choix:
                compte[m]["perte"] += marche.vraie[choix] - marche.vraie[vraie]
    print(f"\nQuelle marque satisfait le moins ? {len(tirages)} marchés simulés, {par_marque} avis par marque")
    print(f"{'':42}{'bonne':>8}{'mauvaise':>10}{'attendre':>10}{'écart moyen si mauvaise':>26}")
    for m, c in compte.items():
        ecart = 100 * c["perte"] / c["fausse"] if c["fausse"] else 0
        print(f"{m:42}{c['juste'] / len(tirages):>8.0%}{c['fausse'] / len(tirages):>10.0%}{c['attendre'] / len(tirages):>10.0%}"
              f"{ecart:>19.1f} points")


if __name__ == "__main__":
    if sys.argv[1:2] == ["lire"]:
        lire_avec_modele(sys.argv[2] if len(sys.argv) > 2 else "test")
    else:
        comparer(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
