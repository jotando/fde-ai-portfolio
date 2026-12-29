"""Petit réseau convolutif 1D : il apprend ses propres motifs à partir du signal brut."""

import numpy as np
import torch
from torch import nn


class Reseau(nn.Module):
    def __init__(self, classes: int = 4) -> None:
        super().__init__()

        def bloc(entree: int, sortie: int) -> nn.Sequential:
            return nn.Sequential(nn.Conv1d(entree, sortie, 7, padding=3), nn.BatchNorm1d(sortie),
                                 nn.ReLU(), nn.MaxPool1d(2))

        self.convolutions = nn.Sequential(bloc(2, 16), bloc(16, 32), bloc(32, 48))
        self.sortie = nn.Linear(96, classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.convolutions(x)
        return self.sortie(torch.cat([h.mean(dim=2), h.amax(dim=2)], dim=1))


def entrainer(X: np.ndarray, y: np.ndarray, X_val: np.ndarray, y_val: np.ndarray,
              epoques: int = 30, graine: int = 0) -> Reseau:
    """Garde les poids de la meilleure époque sur la validation, jamais sur le test."""
    torch.manual_seed(graine)
    reseau = Reseau()
    optimiseur = torch.optim.AdamW(reseau.parameters(), lr=3e-3, weight_decay=1e-2)
    entrees, cibles = torch.from_numpy(X), torch.from_numpy(y)
    meilleur, poids = -1.0, None
    for _ in range(epoques):
        reseau.train()
        for lot in torch.randperm(len(entrees)).split(64):
            optimiseur.zero_grad()
            nn.functional.cross_entropy(reseau(entrees[lot]), cibles[lot]).backward()
            optimiseur.step()
        score = (probabilites(reseau, X_val).argmax(1) == y_val).mean()
        if score > meilleur:
            meilleur, poids = score, {k: v.clone() for k, v in reseau.state_dict().items()}
    reseau.load_state_dict(poids)
    return reseau


@torch.no_grad()
def probabilites(reseau: Reseau, X: np.ndarray) -> np.ndarray:
    reseau.eval()
    return reseau(torch.from_numpy(X)).softmax(dim=1).numpy()
