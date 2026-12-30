"""La passerelle : un point d'entrée unique qui choisit, pour chaque demande, qui répond.

1. Une demande sensible ne quitte jamais le site.
2. Sinon, le modèle hébergé le moins cher qui a prouvé sa qualité répond. Les suivants servent de secours.
3. Sur le site, deux avis doivent concorder, sinon un humain tranche.
4. Réseau coupé : le site prend le relais, et les demandes incertaines attendent dans une file.
"""

import hashlib
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field

from p06_harness_agents.flotte import Disjoncteur

from .confidentialite import masquer, motif_sensible
from .tri import regles

REPONDU, HUMAIN, DIFFERE = "REPONDU", "HUMAIN", "DIFFERE"


@dataclass
class Moteur:
    """Un modèle et la façon de l'appeler. « appeler » reçoit la demande masquée et lève OSError en cas de panne."""

    nom: str
    appeler: Callable[[dict], dict]
    entree: float = 0.0  # euros par million de tokens
    sortie: float = 0.0
    disjoncteur: Disjoncteur = field(default_factory=Disjoncteur)

    def cout(self, r: dict) -> float:
        return (r.get("entree", 0) * self.entree + r.get("sortie", 0) * self.sortie) / 1e6


@dataclass
class Reponse:
    issue: str
    service: str | None = None
    arret: bool | None = None
    motif: str = ""
    moteurs: list[str] = field(default_factory=list)
    cout: float = 0.0
    secondes: float = 0.0
    danger: bool = False


def accord(avis: list[dict]) -> dict | None:
    """Le service et l'arrêt doivent chacun être confirmés par deux avis au moins."""
    decision = {}
    for champ in ("service", "arret"):
        valeur, voix = Counter(a[champ] for a in avis).most_common(1)[0]
        if voix < 2:
            return None
        decision[champ] = valeur
    return decision


class Passerelle:
    def __init__(self, heberges: list[Moteur], site: Moteur | None = None, budget: float = 1.0,
                 arbitre: Moteur | None = None) -> None:
        self.heberges = heberges  # du moins cher au plus cher, voir selection.py
        self.site = site
        self.budget = budget  # euros par période : protège surtout d'un programme qui s'emballe
        self.arbitre = arbitre  # variante « vote », mesurée puis écartée : voir le README
        self.depense = 0.0
        self.cache: dict[str, Reponse] = {}
        self.file: list[dict] = []
        self.journal: list[dict] = []

    def traiter(self, demande: dict) -> Reponse:
        # L'étiquette et le texte brut servent à décider. Seul le texte masqué est transmis.
        motif = motif_sensible(demande["programme"], demande["texte"])
        transmise = {"id": demande["id"], "texte": masquer(demande["texte"])}
        cle = hashlib.sha256(f"{bool(motif)}|{transmise['texte']}".encode()).hexdigest()
        if cle in self.cache:
            deja = self.cache[cle]
            reponse = Reponse(deja.issue, deja.service, deja.arret, "déjà répondu", ["cache"])
        else:
            reponse = self._sur_site(transmise, f"reste sur le site : {motif}") if motif else self._ouverte(transmise)
            if reponse.issue == REPONDU:
                self.cache[cle] = reponse
        if reponse.issue == DIFFERE:
            self.file.append(demande)
        self.depense += reponse.cout
        self.journal.append({"id": demande["id"], "sensible": motif, "issue": reponse.issue, "motif": reponse.motif,
                             "moteurs": reponse.moteurs, "cout": reponse.cout})
        return reponse

    def vider_file(self) -> list[Reponse]:
        """À appeler au retour du réseau."""
        attente, self.file = self.file, []
        return [self.traiter(d) for d in attente]

    def _consulter(self, moteur: Moteur | None, demande: dict, reponse: Reponse) -> dict | None:
        if moteur is None or not moteur.disjoncteur.autorise():
            return None
        try:
            r = moteur.appeler(demande)
        except OSError:
            moteur.disjoncteur.noter(True)
            return None
        moteur.disjoncteur.noter(False)
        reponse.moteurs.append(moteur.nom)
        reponse.cout += moteur.cout(r)
        reponse.secondes += r.get("secondes", 0)
        return r

    def _ouverte(self, demande: dict) -> Reponse:
        if self.depense >= self.budget:
            return self._sur_site(demande, "budget épuisé")
        reponse = Reponse(HUMAIN)
        for moteur in self.heberges:
            if avis := self._consulter(moteur, demande, reponse):
                if self.arbitre:
                    return self._voter(demande, avis, reponse)
                return self._repondre(reponse, avis, "modèle hébergé")
        reponse = self._sur_site(demande, "réseau coupé")
        # Hors ligne, une demande incertaine attend le réseau, sauf si quelqu'un est peut-être en danger.
        if reponse.issue == HUMAIN and not reponse.danger:
            reponse.issue = DIFFERE
        return reponse

    def _sur_site(self, demande: dict, motif: str) -> Reponse:
        """Le modèle du site est moins fiable : il faut que les mots-clés confirment, sinon un humain tranche."""
        reponse, avis = Reponse(HUMAIN, motif=motif), [regles(demande["texte"])]
        if r := self._consulter(self.site, demande, reponse):
            avis.append(r)
        reponse.danger = any(a["service"] == "SECURITE" for a in avis)
        decision = accord(avis)
        return self._repondre(reponse, decision, motif) if decision else reponse

    def _voter(self, demande: dict, avis: dict, reponse: Reponse) -> Reponse:
        votes = [regles(demande["texte"]), avis]
        if not accord(votes) and (r := self._consulter(self.arbitre, demande, reponse)):
            votes.append(r)
        decision = accord(votes)
        return self._repondre(reponse, decision, "vote") if decision else reponse

    @staticmethod
    def _repondre(reponse: Reponse, decision: dict, motif: str) -> Reponse:
        reponse.issue, reponse.motif = REPONDU, motif
        reponse.service, reponse.arret = decision["service"], decision["arret"]
        return reponse
