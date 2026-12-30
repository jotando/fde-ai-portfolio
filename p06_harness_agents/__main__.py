"""Harness d'agents gouverné.

uv run python -m p06_harness_agents panne                                 simulation, sans LLM
uv run python -m p06_harness_agents comparer [modele] [passages]          boucle du projet 5 contre harness
uv run python -m p06_harness_agents certifier <agent> [modele] [passages] évalue et certifie un agent
"""

import json
import sys
import time
from collections import Counter
from functools import partial
from pathlib import Path

from commun.llm import LLM, appeler_llm, modele
from p05_agent_litiges.__main__ import construire
from p05_agent_litiges.agent import Agent, regle_fixe

from .flotte import Flotte
from .harness import relancer
from .missions import MISSIONS
from .simulation import main as simuler_panne

SORTIES = Path("sorties")


def boucle_projet_5(llm: LLM, passages: int) -> list[dict]:
    """La référence : même modèle, mêmes outils, mêmes garde-fous, mais sans harness."""
    lignes = []
    for d, attendu in MISSIONS["litiges_factures"].jeu() * passages:
        debut = time.perf_counter()
        agent = Agent(construire(d), relancer(llm))
        obtenu = agent.traiter()["action"]
        verdict = "juste" if obtenu == attendu else "escalade" if obtenu == "ESCALADER" else "mauvaise"
        lignes.append({"tache": d["id"], "attendu": attendu, "obtenu": obtenu, "verdict": verdict,
                       "etapes": len(agent.journal), "secondes": round(time.perf_counter() - debut, 1)})
        print(f"  projet 5  {lignes[-1]}", flush=True)
    return lignes


def resumer(nom: str, lignes: list[dict]) -> str:
    bilan = Counter(ligne["verdict"] for ligne in lignes)
    n = len(lignes)
    return (f"{nom:<22} justes {bilan['juste']}/{n}, mauvaises {bilan['mauvaise']}, vers un humain {bilan['escalade']}, "
            f"{sum(x['etapes'] for x in lignes) / n:.1f} étapes, {sum(x['secondes'] for x in lignes) / n:.0f} s par dossier")


def certifier(agent: str, nom: str, llm: LLM, passages: int) -> list[dict]:
    """Évalue l'agent et enregistre son certificat, avec la trace complète."""
    flotte = Flotte({nom: llm})
    bilan = flotte.certifier(agent, nom, passages)
    lignes = bilan.pop("lignes")
    for ligne in lignes:
        print(f"  harness   {ligne}", flush=True)
    print(f"  certificat : {json.dumps(bilan, ensure_ascii=False)}")
    SORTIES.mkdir(exist_ok=True)
    fichier = SORTIES / f"p06_{agent}_{nom.replace('/', '_').replace(':', '_')}.json"
    fichier.write_text(json.dumps({**bilan, "lignes": lignes}, ensure_ascii=False, indent=2), encoding="utf-8")
    return lignes


def main() -> None:
    commande, *reste = sys.argv[1:] or ["aide"]
    if commande == "panne":
        simuler_panne()
    elif commande == "comparer":
        nom, passages = (reste[0] if reste else modele()), int(reste[1]) if len(reste) > 1 else 1
        llm = partial(appeler_llm, nom=nom)
        harness = certifier("litiges_factures", nom, llm, passages)
        reference = boucle_projet_5(llm, passages)
        fixe = sum(regle_fixe(construire(d).motifs()) == a for d, a in MISSIONS["litiges_factures"].jeu())
        print(f"\n{nom}\n{'Règle fixe':<22} justes {fixe}/{len(MISSIONS['litiges_factures'].jeu())}")
        print(resumer("Boucle du projet 5", reference))
        print(resumer("Harness", harness))
    elif commande == "certifier" and reste and reste[0] in MISSIONS:
        nom, passages = (reste[1] if len(reste) > 1 else modele()), int(reste[2]) if len(reste) > 2 else 1
        print(resumer("Harness", certifier(reste[0], nom, partial(appeler_llm, nom=nom), passages)))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
