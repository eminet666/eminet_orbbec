r"""Lanceur : exécute extraction\view_skeleton.py (même ligne de commande)."""
import os, runpy, sys
_target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extraction", "view_skeleton.py")
sys.argv[0] = _target
runpy.run_path(_target, run_name="__main__")
