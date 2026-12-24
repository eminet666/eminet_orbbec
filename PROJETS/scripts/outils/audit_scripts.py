# -*- coding: utf-8 -*-
r"""
audit_scripts.py - Repère les fichiers de même nom dans scripts\ (lanceur + vraie implémentation, ou copies périmées).
Lecture seule : n'écrit, ne déplace et ne supprime rien.

    python outils\audit_scripts.py

Un lanceur à la racine doit être court (appelle runpy) ; une COPIE COMPLÈTE à la racine alors qu'une autre existe dans un
sous-dossier est le piège : l'interface lance l'une, on corrige l'autre. Code de sortie : 0 = rien à signaler, 1 = à examiner.
"""
import difflib, hashlib, os, sys, time
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # ...\scripts
SKIP_DIRS = {"__pycache__", "_patch_backup", "_avant_reorganisation", ".git", ".venv", ".venv312", "models", "node_modules"}
SKIP_FILES = {"__init__.py"}


def kind(text: str) -> str:
    n = len(text.splitlines())
    return "lanceur " if n <= 12 and ("runpy" in text or "Lanceur" in text) else "complet "


def scan():
    groups = defaultdict(list)
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
        for f in files:
            if f.endswith(".py") and f not in SKIP_FILES:
                p = os.path.join(d, f)
                groups[f].append(p)
    return {k: v for k, v in groups.items() if len(v) > 1}


def main() -> int:
    groups = scan()
    if not groups:
        print("Aucun fichier .py en double dans scripts\\.")
        return 0
    bad = 0
    print(f"Dossier : {ROOT}\nFichiers de même nom dans plusieurs dossiers : {len(groups)}\n")
    for name in sorted(groups):
        paths = sorted(groups[name], key=lambda p: (p.count(os.sep), p))
        info = []
        for p in paths:
            text = open(p, encoding="utf-8", errors="replace").read()
            info.append((p, text, kind(text), hashlib.sha256(open(p, "rb").read()).hexdigest()[:8], os.path.getmtime(p)))
        print(name)
        newest = max(i[4] for i in info)
        for p, text, k, h, mt in info:
            rel = os.path.relpath(p, ROOT)
            print(f"   [{k}] {len(text.splitlines()):4d} lignes  {h}  {time.strftime('%Y-%m-%d %H:%M', time.localtime(mt))}  {rel}"
                  + ("   <- le plus récent" if mt == newest and k.strip() == "complet"
                     and len({i[3] for i in info if i[2].strip() == "complet"}) > 1 else ""))
        full = [i for i in info if i[2].strip() == "complet"]
        if len(full) > 1:
            hashes = {i[3] for i in full}
            if len(hashes) == 1:
                print("   !! copies complètes IDENTIQUES : garder une seule, l'autre devient un lanceur")
            else:
                a, b = full[0][1].splitlines(), full[1][1].splitlines()
                diff = sum(1 for l in difflib.ndiff(a, b) if l[:1] in "+-")
                print(f"   !! copies complètes DIFFÉRENTES ({diff} lignes d'écart) : l'une est périmée, vérifier laquelle l'interface lance")
            bad += 1
        print()
    print("RÉSULTAT : " + ("rien à signaler" if bad == 0 else f"{bad} fichier(s) à examiner"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
