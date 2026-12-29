"""Style commun des graphiques : palette lisible en cas de daltonisme, axes discrets."""

import matplotlib.pyplot as plt

BLEU, ORANGE, VERT, GRIS, TEXTE = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#191919"


def appliquer() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "figure.facecolor": "white", "axes.facecolor": "white", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#cccccc",
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#ececec", "axes.axisbelow": True,
        "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.labelcolor": "#666666",
        "text.color": TEXTE, "xtick.color": "#666666", "ytick.color": "#666666",
        "lines.linewidth": 2, "legend.frameon": False,
    })
