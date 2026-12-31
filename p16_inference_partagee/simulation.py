"""Une heure de la plateforme, seconde par seconde. Aucun vrai modèle n'est appelé.

Un serveur de modèles écrit plusieurs réponses à la fois : plus elles sont nombreuses, plus chacune avance lentement.
Quand toutes les places sont prises, les demandes attendent. La politique choisit qui passe en premier.
"""

import math
import random
import tomllib
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

CONFIG = tomllib.loads((Path(__file__).parent / "plateforme.toml").read_text(encoding="utf-8"))
PAS = 0.1               # secondes
DUREE = 3600
POLITIQUES = ("file unique", "priorité", "partage")
SCENARIOS = ("normal", "lot", "emballement", "panne")


@dataclass
class Demande:
    service: str
    interactive: bool
    arrivee: float
    question: float
    reponse: float
    debut: float | None = None      # premier mot écrit
    fin: float | None = None
    reste_question: float = 0
    reste_reponse: float = 0

    def remettre_a_zero(self) -> None:
        self.reste_question, self.reste_reponse, self.debut = self.question, self.reponse, None


@dataclass
class Serveur:
    en_marche: bool = True
    actives: list[Demande] = field(default_factory=list)


def longueur(alea: random.Random, moyenne: float) -> float:
    """Beaucoup de textes courts, quelques longs."""
    return max(10.0, alea.lognormvariate(math.log(moyenne) - 0.18, 0.6))


def trafic(scenario: str, graine: int) -> list[Demande]:
    alea = random.Random(graine)
    u, demandes = CONFIG["usage"], []

    def flux(service: str, debit: float, debut: float, fin: float) -> None:
        t = debut + alea.expovariate(debit)
        while t < fin:
            demandes.append(Demande(service, True, t, longueur(alea, u["question"]), longueur(alea, u["reponse"])))
            t += alea.expovariate(debit)

    for service in u["services"]:
        flux(service, u["demandes_par_seconde"], 0, DUREE)
    if scenario == "lot":
        lot = CONFIG["lot"]
        demandes += [Demande(lot["service"], False, 600.0, longueur(alea, lot["question"]), longueur(alea, lot["reponse"]))
                     for _ in range(lot["documents"])]
    if scenario == "emballement":
        flux(CONFIG["emballement"]["service"], CONFIG["emballement"]["demandes_par_seconde"], 600, 1500)
    return sorted(demandes, key=lambda d: d.arrivee)


class Attente:
    """Les demandes en attente, et la règle qui désigne la suivante."""

    def __init__(self, politique: str):
        self.politique = politique
        self.files: dict[tuple, deque[Demande]] = defaultdict(deque)

    def _cle(self, d: Demande) -> tuple:
        return {"file unique": (), "priorité": (d.interactive,), "partage": (d.interactive, d.service)}[self.politique]

    def ajouter(self, d: Demande, devant: bool = False) -> None:
        file = self.files[self._cle(d)]
        file.appendleft(d) if devant else file.append(d)

    def suivante(self, en_cours: Counter, places_libres: int, places: int) -> Demande | None:
        """en_cours : demandes déjà servies par (interactif, service)."""
        if self.politique == "file unique":
            return self.files[()].popleft() if self.files[()] else None
        # Le travail de fond laisse un quart des places libres : une demande interactive entre alors sans attendre.
        fond_admis = places_libres > places // 4
        candidats = [c for c, f in self.files.items() if f and (c[0] or fond_admis)]
        if not candidats:
            return None
        # L'interactif d'abord ; puis, en partage, le service qui occupe le moins de places.
        choix = min(candidats, key=lambda c: (not c[0], en_cours[c] if self.politique == "partage" else 0))
        return self.files[choix].popleft()


def simuler(politique: str, scenario: str, serveurs: int, graine: int) -> list[Demande]:
    s = CONFIG["serveur"]
    demandes = trafic(scenario, graine)
    a_venir, attente, reprises = deque(demandes), Attente(politique), []
    parc = [Serveur() for _ in range(serveurs)]
    for d in demandes:
        d.remettre_a_zero()
    for etape in range(int(DUREE / PAS)):
        t = etape * PAS
        while a_venir and a_venir[0].arrivee <= t:
            attente.ajouter(a_venir.popleft())
        if scenario == "panne" and etape == int(1200 / PAS):        # un serveur s'arrête pendant dix minutes
            parc[0].en_marche = False
            reprises = [(t + s["delai_panne"], d) for d in parc[0].actives]
            parc[0].actives = []
        if scenario == "panne" and etape == int(1800 / PAS):
            parc[0].en_marche = True
        for quand, d in [r for r in reprises if r[0] <= t]:
            d.remettre_a_zero()
            attente.ajouter(d, devant=True)
            reprises.remove((quand, d))

        marche = [x for x in parc if x.en_marche]
        places = s["places"] * len(marche)
        en_cours = Counter((d.interactive, d.service) for x in marche for d in x.actives)
        libres = places - sum(en_cours.values())
        while libres > 0 and (d := attente.suivante(en_cours, libres, places)):
            min(marche, key=lambda x: len(x.actives)).actives.append(d)
            en_cours[d.interactive, d.service] += 1
            libres -= 1

        for x in marche:
            lecture = s["debit_lecture"] * PAS
            ecrivent = [d for d in x.actives if d.reste_question <= 0]
            for d in x.actives:                                     # les questions sont lues l'une après l'autre
                if d.reste_question > 0 and lecture > 0:
                    lu = min(lecture, d.reste_question)
                    d.reste_question -= lu
                    lecture -= lu
            if ecrivent:
                avance = min(s["debit_max"], s["debit_total"] / len(ecrivent)) * PAS
                for d in ecrivent:
                    d.debut = d.debut if d.debut is not None else t + PAS
                    d.reste_reponse -= avance
                    if d.reste_reponse <= 0:
                        d.fin = t + PAS
                x.actives = [d for d in x.actives if d.fin is None]
    return demandes


def attentes(demandes: list[Demande], sauf: str | None = None) -> list[float]:
    """Attente du premier mot pour les demandes interactives. Une demande jamais servie compte jusqu'à la fin."""
    return sorted((d.debut if d.debut is not None else DUREE) - d.arrivee
                  for d in demandes if d.interactive and d.service != sauf)


def resumer(politique: str, scenario: str, serveurs: int, graine: int) -> dict:
    demandes = simuler(politique, scenario, serveurs, graine)
    # On juge ce que subissent les autres services, pas celui qui cause l'incident.
    fautif = {"lot": CONFIG["lot"]["service"], "emballement": CONFIG["emballement"]["service"]}.get(scenario)
    v = attentes(demandes, sauf=fautif)
    fond = [d for d in demandes if not d.interactive]
    return {
        "tenue": sum(x <= CONFIG["objectif"]["attente_max"] for x in v) / len(v),
        "p95": v[int(0.95 * len(v))],
        "pire": v[-1],
        "lot_fini": (max(d.fin for d in fond) - fond[0].arrivee) / 60 if fond and all(d.fin for d in fond) else None,
    }
