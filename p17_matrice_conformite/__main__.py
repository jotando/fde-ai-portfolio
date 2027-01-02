"""python -m p17_matrice_conformite [mise_au_point|test|exemple] : construit les matrices et les compare à la vérité."""

import sys
import time
from functools import partial

from commun.llm import appeler_mesure, modele

from .dossiers import DOSSIERS, Dossier, fabriquer
from .matrice import construire, demande_directe, normaliser, par_mots_cles

LONGUEUR = 12_000  # certains modèles réfléchissent longuement avant de répondre


def noter(dossier: Dossier, resultat: dict) -> dict[str, int]:
    attendus = {normaliser(e): s for e, s in dossier.exigences.items()}
    obtenus = {normaliser(x["exigence"]): x["statut"] for x in resultat["matrice"]}
    trouves = set(resultat["contradictions"])
    return {"exigences": len(attendus),
            "retrouvees": len(attendus.keys() & obtenus.keys()),
            "en_trop": len(obtenus.keys() - attendus.keys()),
            "statuts_justes": sum(obtenus.get(e) == s for e, s in attendus.items()),
            "fausses_conformites": sum(s != "CONFORME" and obtenus.get(e) == "CONFORME" for e, s in attendus.items()),
            "a_relire": sum(s == "A_RELIRE" for s in obtenus.values()),
            "non_conformes": sum(s != "CONFORME" for s in attendus.values()),
            "contradictions": len(dossier.contradictions),
            "contradictions_trouvees": len(dossier.contradictions & trouves),
            "fausses_contradictions": len(trouves - dossier.contradictions)}


def evaluer(lot: str) -> None:
    jetons = {"entree": 0, "sortie": 0}

    def llm(messages: list[dict], schema: dict) -> dict:
        reponse, usage = appeler_mesure(messages, schema, longueur=LONGUEUR)
        for k in jetons:
            jetons[k] += usage[k]
        return reponse

    dossiers = [fabriquer(lot, g) for g in DOSSIERS[lot]]
    cles = [(len(set(par_mots_cles(d.cahier)) & set(d.exigences)), len(set(par_mots_cles(d.cahier)) - set(d.exigences))) for d in dossiers]
    print(f"{modele()}, lot {lot}, {len(dossiers)} dossiers")
    print(f"mots-clés : {sum(a for a, _ in cles)}/{sum(len(d.exigences) for d in dossiers)} exigences, {sum(b for _, b in cles)} en trop")
    for nom, methode in (("directe", lambda d: demande_directe(d.cahier, d.reponse, llm)),
                         ("controlee", lambda d: construire(d.cahier, d.chapitres, d.reponse, llm))):
        total: dict[str, int] = {}
        jetons.update(entree=0, sortie=0)
        debut = time.perf_counter()
        for d in dossiers:
            resultat = methode(d)
            for k, v in noter(d, resultat).items():
                total[k] = total.get(k, 0) + v
            for e in sorted(d.contradictions ^ set(resultat["contradictions"])):
                print(f"   {nom} {d.nom} : contradiction {'manquée' if e in d.contradictions else 'inventée'} : {e}")
            lus = {normaliser(x["exigence"]): x for x in resultat["matrice"]}
            for e, s in d.exigences.items():
                x = lus.get(normaliser(e), {"statut": "OUBLIEE"})
                if x["statut"] != s:
                    print(f"   {nom} {d.nom} : {x['statut']} au lieu de {s} | {e} | {x.get('explication', '')}")
        t = total
        print(f"{nom} : {t['retrouvees']}/{t['exigences']} exigences ({t['en_trop']} en trop), {t['statuts_justes']}/{t['exigences']} statuts justes, {t['a_relire']} à relire, "
              f"{t['fausses_conformites']}/{t['non_conformes']} fausses conformités, "
              f"{t['contradictions_trouvees']}/{t['contradictions']} contradictions ({t['fausses_contradictions']} fausses), "
              f"{(time.perf_counter() - debut) / len(dossiers):.0f} s et {(jetons['entree'] + jetons['sortie']) / len(dossiers):.0f} tokens par dossier", flush=True)


def exemple(graine: int = 2) -> None:
    d = fabriquer("mise_au_point", graine)
    print(d.cahier, "\n\n", d.reponse, "\n", sep="\n")
    r = construire(d.cahier, d.chapitres, d.reponse, partial(lambda m, s: appeler_mesure(m, s, longueur=LONGUEUR)[0]))
    for x in sorted(r["matrice"], key=lambda x: x["statut"] == "CONFORME"):
        print(f"{x['statut']:13} {x['exigence']}\n{'':14}{' / '.join(x['preuves']) or 'aucun passage trouvé'}")
    for e, v in r["contradictions"].items():
        print(f"CONTRADICTION {e} : " + ", ".join(f"{c} = {n}" for c, n in v.items()))


if __name__ == "__main__":
    commande = sys.argv[1] if len(sys.argv) > 1 else "test"
    exemple() if commande == "exemple" else evaluer(commande)
