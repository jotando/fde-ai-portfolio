"""Projet 7 : passerelle IA frugale.

uv run python -m p07_passerelle_frugale                                 compare les politiques (sans LLM)
uv run python -m p07_passerelle_frugale choisir                         classe les modèles hébergés (sans LLM)
uv run python -m p07_passerelle_frugale coupure                         simule une coupure réseau (sans LLM)
uv run python -m p07_passerelle_frugale enregistrer <modele> [lot]      fait répondre un modèle hébergé
uv run python -m p07_passerelle_frugale enregistrer-site <modele> [lot] fait répondre un modèle local (Ollama)
"""

import os
import sys

from .enregistrer import enregistrer
from .evaluer import comparer, coupure, detection
from .selection import choisir, modeles_du_site, noter


def main() -> None:
    commande, *reste = sys.argv[1:] or ["comparer"]
    if commande == "comparer":
        for titre, ouvertes in (("48 demandes de test", False), ("dont 33 non sensibles", True)):
            print(f"{titre:<60}{'justes':>8}{'faux':>6}{'humain':>8}{'€/1000':>9}{'sensibles sortis':>18}")
            for nom, r in comparer(ouvertes_seulement=ouvertes).items():
                print(f"{nom:<60}{r['justes']:>8}{r['faux']:>6}{r['humain']:>8}{r['euros_pour_1000']:>9.3f}{r['sensibles_sortis']:>18}")
            print()
        print("Filtre de confidentialité :", detection())
    elif commande == "choisir":
        for i, m in enumerate(choisir()):
            print("retenu " if i == 0 else "secours", noter(m))
    elif commande == "coupure":
        for site in [None, *modeles_du_site()]:
            print(site or "sans modèle sur le site", coupure(site))
    elif commande in ("enregistrer", "enregistrer-site") and reste:
        local = commande == "enregistrer-site"
        # Certaines passerelles d'entreprise préfixent le nom des modèles.
        prefixe = "" if local else os.getenv("LLM_PREFIXE", "")
        print(enregistrer(reste[0], reste[1] if len(reste) > 1 else "test", local, prefixe))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
