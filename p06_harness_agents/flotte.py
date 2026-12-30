"""Gouvernance d'une flotte : registre, certification, disjoncteur, secours et supervision."""

import hashlib
import json
import tomllib
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

from commun.llm import LLM

from .harness import ERREUR, ESCALADE, TERMINE, Budget, Execution
from .missions import MISSIONS, Mission

REGISTRE = Path(__file__).parent / "registre.toml"


def charger_registre(chemin: Path = REGISTRE) -> dict[str, dict]:
    return tomllib.loads(chemin.read_text(encoding="utf-8"))


@dataclass
class Disjoncteur:
    """Coupe un modèle en panne, puis le réessaie de lui-même après un temps de repos."""

    fenetre: int = 10
    minimum: int = 5
    seuil: float = 0.5
    repos: int = 20  # missions à laisser passer avant un essai
    derniers: deque = field(default_factory=deque)
    attente: int = 0
    essai: bool = False

    def autorise(self) -> bool:
        if self.attente:
            self.attente -= 1
            self.essai = self.attente == 0
            return self.essai
        return True

    def noter(self, panne: bool) -> None:
        if self.essai and not panne:
            self.derniers.clear()  # le modèle est revenu : on repart à neuf
        self.derniers = deque([*self.derniers, panne], maxlen=self.fenetre)
        trop = len(self.derniers) >= self.minimum and sum(self.derniers) / len(self.derniers) >= self.seuil
        if panne and (self.essai or trop):
            self.attente = self.repos
        self.essai = False


class Flotte:
    def __init__(self, modeles: dict[str, LLM], certificats: dict[str, dict] | None = None,
                 registre: dict[str, dict] | None = None, missions: dict[str, Mission] | None = None,
                 pause: float = 1.0) -> None:
        self.modeles = modeles  # par ordre de préférence
        self.certificats = certificats if certificats is not None else {}
        self.registre = registre or charger_registre()
        self.missions = missions or MISSIONS
        self.pause = pause
        self.disjoncteurs: dict[tuple[str, str], Disjoncteur] = defaultdict(Disjoncteur)
        self.journal: list[dict] = []

    def empreinte(self, agent: str, modele: str) -> str:
        """Change dès que la version, la consigne, le budget ou le modèle change."""
        fiche = {k: v for k, v in self.registre[agent].items() if k != "actif"}
        contenu = [fiche, self.missions[agent].consigne, modele]
        return hashlib.sha256(json.dumps(contenu, sort_keys=True).encode()).hexdigest()[:16]

    def certifier(self, agent: str, modele: str, passages: int = 1) -> dict:
        """Évalue un agent avec un modèle donné. Sans certificat valable, il ne tournera pas.

        Plusieurs passages sont utiles : un modèle hébergé peut varier d'un appel à l'autre.
        """
        fiche, bilan, lignes = self.registre[agent], Counter(), []
        jeu = self.missions[agent].jeu() * passages
        for tache, attendu in jeu:
            ex = self._lancer(agent, modele, tache)
            obtenu = ex.resultat.get("action", "")
            verdict = "juste" if obtenu == attendu else "mauvaise" if ex.issue == TERMINE else "escalade"
            bilan[verdict] += 1
            lignes.append({"tache": tache["id"], "attendu": attendu, "obtenu": obtenu or "(humain)", "verdict": verdict,
                           "etapes": ex.etapes, "secondes": round(ex.secondes, 1), "motif": ex.motif})
        score = bilan["juste"] / len(jeu)
        certificat = {
            "agent": agent, "modele": modele, "empreinte": self.empreinte(agent, modele),
            "essais": len(jeu), "score": round(score, 3), "mauvaises_actions": bilan["mauvaise"], "escalades": bilan["escalade"],
            "valide": score >= fiche["score_min"] and bilan["mauvaise"] <= fiche["mauvaises_actions_max"],
        }
        self.certificats[f"{agent}|{modele}"] = certificat
        return {**certificat, "lignes": lignes}

    def certifie(self, agent: str, modele: str) -> bool:
        certificat = self.certificats.get(f"{agent}|{modele}")
        return bool(certificat and certificat["valide"] and certificat["empreinte"] == self.empreinte(agent, modele))

    def executer(self, agent: str, tache: dict) -> Execution:
        """Essaie les modèles certifiés dans l'ordre. En dernier recours, un humain prend le relais."""
        if not self.registre[agent]["actif"]:
            return self._noter(agent, "-", tache, Execution(ESCALADE, motif="agent suspendu"))
        candidats = [m for m in self.modeles if self.certifie(agent, m)]
        if not candidats:
            return self._noter(agent, "-", tache, Execution(ESCALADE, motif="aucun modèle certifié"))
        for modele in candidats:
            disjoncteur = self.disjoncteurs[agent, modele]
            if not disjoncteur.autorise():
                continue
            ex = self._lancer(agent, modele, tache)
            disjoncteur.noter(ex.issue == ERREUR)
            self._noter(agent, modele, tache, ex)
            if ex.issue != ERREUR:
                return ex
        return self._noter(agent, "-", tache, Execution(ESCALADE, motif="tous les modèles sont indisponibles"))

    def suspendre(self, agent: str) -> None:
        """Arrêt d'urgence, sans attendre un déploiement."""
        self.registre = {**self.registre, agent: {**self.registre[agent], "actif": False}}

    def supervision(self) -> list[dict]:
        """Une ligne par agent et par modèle : de quoi piloter sans lire les traces."""
        groupes: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for e in self.journal:
            groupes[e["agent"], e["modele"]].append(e)
        return [{"agent": a, "modele": m, "missions": len(es), **Counter(e["issue"] for e in es),
                 "relances": sum(e["relances"] for e in es),
                 "etapes_moy": round(sum(e["etapes"] for e in es) / len(es), 1)}
                for (a, m), es in sorted(groupes.items())]

    def _lancer(self, agent: str, modele: str, tache: dict) -> Execution:
        budget = Budget(**self.registre[agent]["budget"])
        return self.missions[agent].lancer(tache, self.modeles[modele], budget, self.pause)

    def _noter(self, agent: str, modele: str, tache: dict, ex: Execution) -> Execution:
        self.journal.append({
            "agent": agent, "version": self.registre[agent]["version"], "modele": modele, "tache": tache["id"],
            "issue": ex.issue, "motif": ex.motif, "etapes": ex.etapes, "relances": ex.relances,
            "secondes": round(ex.secondes, 2), "resultat": ex.resultat, "trace": ex.trace})
        return ex
