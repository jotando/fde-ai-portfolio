"""Ce qu'un prototype n'a pas : savoir qui parle, limiter, et ne pas s'acharner sur un modèle en panne."""

import hashlib
import json
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable
from pathlib import Path


def empreinte(cle: str) -> str:
    return hashlib.sha256(cle.encode()).hexdigest()


def charger_cles(fichier: Path) -> dict[str, str]:
    """empreinte de la clé -> nom du profil. Le service ne connaît jamais les clés elles-mêmes."""
    return json.loads(fichier.read_text(encoding="utf-8"))


class Debit:
    """Au plus « maximum » questions par minute et par client."""

    def __init__(self, maximum: int, horloge: Callable[[], float] = time.monotonic) -> None:
        self.maximum, self.horloge = maximum, horloge
        self.passages: dict[str, deque] = defaultdict(deque)
        self.verrou = threading.Lock()

    def accepte(self, client: str) -> bool:
        with self.verrou:
            file, maintenant = self.passages[client], self.horloge()
            while file and maintenant - file[0] >= 60:
                file.popleft()
            if len(file) >= self.maximum:
                return False
            file.append(maintenant)
            return True


class Disjoncteur:
    """Après « seuil » pannes de suite, refuse tout de suite pendant « repos » secondes, puis laisse passer un seul essai."""

    def __init__(self, seuil: int = 5, repos: float = 10, horloge: Callable[[], float] = time.monotonic) -> None:
        self.seuil, self.repos, self.horloge = seuil, repos, horloge
        self.pannes, self.reprise = 0, 0.0
        self.verrou = threading.Lock()

    @property
    def ouvert(self) -> bool:
        return self.pannes >= self.seuil

    def autorise(self) -> bool:
        with self.verrou:
            if not self.ouvert:
                return True
            if self.horloge() < self.reprise:
                return False
            self.reprise = self.horloge() + self.repos  # cet appel est l'essai, les suivants attendent son résultat
            return True

    def noter(self, panne: bool) -> None:
        with self.verrou:
            self.pannes = self.pannes + 1 if panne else 0
            if panne:
                self.reprise = self.horloge() + self.repos
