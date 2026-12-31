"""uv run python -m p16_inference_partagee [incidents|parc]"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from .simulation import CONFIG, POLITIQUES, SCENARIOS, resumer

TIRAGES = range(100, 105)
SERVEURS = 2


def lancer(cas: list[tuple]) -> dict[tuple, list[dict]]:
    essais = [(*c, g) for c in cas for g in TIRAGES]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as groupe:
        resultats = list(groupe.map(resumer, *zip(*essais, strict=True)))
    return {c: resultats[i * len(TIRAGES):(i + 1) * len(TIRAGES)] for i, c in enumerate(cas)}


def tient(r: list[dict]) -> bool:
    """L'objectif doit être tenu à chaque tirage, pas en moyenne."""
    return min(x["tenue"] for x in r) >= CONFIG["objectif"]["part"]


def incidents() -> None:
    o = CONFIG["objectif"]
    print(f"{SERVEURS} serveurs, {len(TIRAGES)} tirages. Objectif : {o['part']:.0%} des premiers mots en moins de {o['attente_max']} s.")
    print("Mesuré sur les services qui ne causent pas l'incident.\n")
    print(f"{'scénario':13}{'politique':14}{'tenue':>7}{'attente p95':>13}{'pire attente':>14}{'lot terminé':>13}{'objectif':>10}")
    for (p, s, _), r in lancer([(p, s, SERVEURS) for s, p in product(SCENARIOS, POLITIQUES)]).items():
        lot = [x["lot_fini"] for x in r]
        print(f"{s:13}{p:14}{mean(x['tenue'] for x in r):>7.0%}{mean(x['p95'] for x in r):>11.1f} s"
              f"{max(x['pire'] for x in r):>12.0f} s{f'{mean(lot):.0f} min' if all(lot) else '':>13}{'oui' if tient(r) else 'NON':>10}")


def parc() -> None:
    print("Combien de serveurs pour tenir l'objectif ?\n")
    print(f"{'scénario':13}{'politique':14}" + "".join(f"{n:>8}" for n in range(1, 7)) + f"{'minimum':>10}")
    r = lancer([(p, s, n) for s, p in product(SCENARIOS, POLITIQUES) for n in range(1, 7)])
    for s, p in product(SCENARIOS, POLITIQUES):
        lignes = [r[p, s, n] for n in range(1, 7)]
        minimum = next((str(n) for n in range(1, 7) if all(tient(x) for x in lignes[n - 1:])), "> 6")
        print(f"{s:13}{p:14}" + "".join(f"{mean(y['tenue'] for y in x):>8.0%}" for x in lignes) + f"{minimum:>10}")


if __name__ == "__main__":
    {"incidents": incidents, "parc": parc}[sys.argv[1] if len(sys.argv) > 1 else "incidents"]()
