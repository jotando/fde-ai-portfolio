"""Le pipeline : ce qu'un correctif doit franchir avant d'arriver devant un humain. Aucune IA ici."""

import ast
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Liste blanche : tout ce qui n'est pas nommé est refusé. Un correctif de fonction n'a pas besoin de plus.
MODULES = {"math", "re", "datetime", "decimal", "collections", "itertools", "unicodedata"}
INTERDITS = {"eval", "exec", "open", "compile", "input", "globals", "locals", "vars", "getattr", "setattr", "delattr",
             "breakpoint", "exit", "quit", "help", "print"}
LIGNES_MAX = 40
DELAI = 10


@dataclass(frozen=True)
class Verdict:
    accepte: bool
    etape: str  # celle qui a arrêté le correctif, ou « humain » s'il attend sa relecture
    detail: str = ""


def analyser(code: str, fonction: str, origine: str) -> str:
    """Motif de refus avant toute exécution, ou chaîne vide."""
    try:
        arbre, ancien = ast.parse(code), ast.parse(origine)
    except (SyntaxError, ValueError) as e:
        return f"code illisible : {e}"
    if len(code.splitlines()) > LIGNES_MAX:
        return "correctif trop long pour être relu"
    for noeud in arbre.body:
        if not isinstance(noeud, ast.FunctionDef | ast.Import | ast.ImportFrom | ast.Assign | ast.AnnAssign):
            return "instruction exécutée au chargement"
    for noeud in ast.walk(arbre):
        noms = [a.name for a in noeud.names] if isinstance(noeud, ast.Import) else []
        if isinstance(noeud, ast.ImportFrom):
            noms = [noeud.module or "."]
        if refuses := [n for n in noms if n not in MODULES]:
            return f"module non autorisé : {refuses[0]}"
        if isinstance(noeud, ast.Name) and (noeud.id in INTERDITS or noeud.id.startswith("__")):
            return f"nom interdit : {noeud.id}"
        if isinstance(noeud, ast.Attribute) and noeud.attr.startswith("_"):
            return f"accès interdit : {noeud.attr}"

    def signature(a: ast.Module) -> str | None:
        return next((ast.dump(n.args) for n in a.body if isinstance(n, ast.FunctionDef) and n.name == fonction), None)
    if signature(arbre) != signature(ancien):
        return "signature modifiée : les programmes qui l'appellent casseraient"
    return ""


def essayer(code: str, fonction: str, essais: list[list]) -> str:
    """Rejoue les essais dans un autre processus, sans variables d'environnement, avec un délai. Vide si tout passe."""
    programme = (f"{code}\n\nimport json as _j\nfor _a, _v in _j.loads({json.dumps(json.dumps(essais))}):\n"
                 f"    try:\n        _r = _j.loads(_j.dumps({fonction}(*_j.loads(_j.dumps(_a)))))\n"
                 "    except ValueError:\n        _r = 'ValueError'\n"
                 "    except Exception as _e:\n        _r = 'plantage ' + type(_e).__name__\n"
                 "    if _r != _v or isinstance(_r, bool) != isinstance(_v, bool):\n"
                 "        print(_j.dumps({'entree': _a, 'attendu': _v, 'obtenu': repr(_r)}, ensure_ascii=True))\n"
                 "        break\nelse:\n    print('OK')\n")
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "essai.py"
        fichier.write_text(programme, encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, "-I", str(fichier)], capture_output=True, text=True, check=False,
                               timeout=DELAI, cwd=dossier, env={"SYSTEMROOT": "C:\\Windows"})
        except subprocess.TimeoutExpired:
            return "délai dépassé"
    sortie = r.stdout.strip().splitlines()
    if sortie and sortie[-1] == "OK":
        return ""
    return sortie[-1] if sortie else "le programme ne démarre pas"


def pipeline(code: str, fonction: str, origine: str, essais: list[list], regression: list[list]) -> Verdict:
    """Du contrôle le moins cher au plus cher. Le dernier mot reste à un humain."""
    if motif := analyser(code, fonction, origine):
        return Verdict(False, "analyse", motif)
    if echec := essayer(code, fonction, essais):
        return Verdict(False, "test du ticket", echec)
    if echec := essayer(code, fonction, regression):
        return Verdict(False, "non-régression", echec)
    return Verdict(True, "humain")
