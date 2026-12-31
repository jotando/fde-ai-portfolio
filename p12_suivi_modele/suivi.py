"""Faire vivre un modèle : contrôler ce qui entre, comparer un remplaçant, ne changer que s'il fait mieux."""

from dataclasses import dataclass, field

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from .donnees import VARIABLES

EXPERT_INUTILE = 150  # € : un expert envoyé pour un dossier simple
COMPLEXE_MANQUE = 900  # € : un dossier complexe parti en gestion simple, repris plus tard
SEUIL = EXPERT_INUTILE / (EXPERT_INUTILE + COMPLEXE_MANQUE)  # au-delà, envoyer un expert coûte moins cher en moyenne
RETARD = 2  # mois avant de savoir si un dossier était complexe
FENETRE = 5  # mois d'historique pour apprendre
GAIN_MINIMAL = 0.02  # un remplaçant doit réduire le coût d'au moins 2 %
PSI_ALERTE = 0.2  # repère d'usage courant pour une dérive notable


def cout(envoi: np.ndarray, complexe: np.ndarray) -> float:
    """Coût moyen par dossier, en euros."""
    return float(np.mean(np.where(envoi, (1 - complexe) * EXPERT_INUTILE, complexe * COMPLEXE_MANQUE)))


def regle(x: np.ndarray) -> np.ndarray:
    """La pratique actuelle, sans IA : un blessé ou un gros montant."""
    return (x[:, 4] == 1) | (x[:, 0] > 3000)


def entrainer(x: np.ndarray, y: np.ndarray) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(max_iter=60, max_leaf_nodes=8, learning_rate=0.1, random_state=0).fit(x, y)


def decider(modele: HistGradientBoostingClassifier, x: np.ndarray) -> np.ndarray:
    return modele.predict_proba(x)[:, 1] > SEUIL


def psi(reference: np.ndarray, actuel: np.ndarray, tranches: int = 10) -> float:
    """Indice de stabilité : 0 si la répartition n'a pas bougé."""
    if len(np.unique(reference)) <= 2:
        parts = [np.array([np.mean(v == 0), np.mean(v != 0)]) for v in (reference, actuel)]
    else:
        bornes = np.quantile(reference, np.linspace(0, 1, tranches + 1)[1:-1])
        parts = [np.bincount(np.searchsorted(bornes, v), minlength=tranches) / len(v) for v in (reference, actuel)]
    r, a = (np.clip(p, 1e-4, None) for p in parts)
    return float(np.sum((a - r) * np.log(a / r)))


def invraisemblables(reference: np.ndarray, x: np.ndarray) -> list[int]:
    """Colonnes dont la valeur typique a changé d'un facteur 3 en un mois : panne de fichier, pas évolution du monde."""
    trouvees = []
    for i in range(x.shape[1]):
        avant, apres = np.median(reference[:, i]), np.median(x[:, i])
        if len(np.unique(reference[:, i])) > 2 and not 1 / 3 < (apres + 1e-9) / (avant + 1e-9) < 3:
            trouvees.append(i)
    return trouvees


@dataclass
class Suivi:
    """Une politique d'exploitation : « fige », « aveugle » (réentraîne et déploie chaque mois) ou « controle »."""

    politique: str
    modele: HistGradientBoostingClassifier
    reference: np.ndarray
    historique: list[tuple[np.ndarray, np.ndarray]]
    versions: int = 1
    journal: list[dict] = field(default_factory=list)
    en_panne: set[int] = field(default_factory=set)  # rangs, dans l'historique, des mois neutralisés

    def recevoir(self, mois: int, x: np.ndarray) -> np.ndarray:
        """Traite les dossiers du mois. Une colonne en panne est neutralisée, les autres continuent de servir."""
        self.recu = x
        if self.politique == "controle":
            pannes = invraisemblables(self.reference, x)
            derives = [VARIABLES[i] for i in range(x.shape[1])
                       if i not in pannes and psi(self.reference[:, i], x[:, i]) > PSI_ALERTE]
            if pannes:
                self.en_panne.add(len(self.historique))
                self.recu = x.copy()
                self.recu[:, pannes] = np.median(self.reference[:, pannes], axis=0)
            if pannes or derives:
                self.journal.append({"mois": mois, "pannes": [VARIABLES[i] for i in pannes], "derives": derives})
        return decider(self.modele, self.recu)

    def apprendre(self, mois: int, y: np.ndarray) -> None:
        """Les réponses arrivent avec RETARD mois de décalage : on n'apprend que sur ce qui est vraiment connu."""
        self.historique.append((self.recu, y))
        if self.politique == "fige":
            return
        connus = self.historique[: len(self.historique) - RETARD][-FENETRE:]
        if self.politique == "aveugle":
            self.modele = entrainer(*map(np.concatenate, zip(*connus, strict=True)))
            self.versions += 1
            return
        *passe, (x_juge, y_juge) = connus  # le mois le plus récent sert de juge, le remplaçant ne l'a pas vu
        candidat = entrainer(*map(np.concatenate, zip(*passe, strict=True)))
        actuel, nouveau = (cout(decider(m, x_juge), y_juge) for m in (self.modele, candidat))
        if nouveau < actuel * (1 - GAIN_MINIMAL):
            # La méthode est validée : on réapprend avec le mois juge, sinon la version livrée aurait un mois de retard.
            self.modele = entrainer(*map(np.concatenate, zip(*connus, strict=True)))
            self.versions += 1
            sains = [x for i, (x, _) in enumerate(self.historique[:len(self.historique) - RETARD])
                     if i not in self.en_panne][-FENETRE:]
            self.reference = np.concatenate(sains)  # une colonne neutralisée fausserait les alertes suivantes
            self.journal.append({"mois": mois, "remplacement": round(1 - nouveau / actuel, 3)})
