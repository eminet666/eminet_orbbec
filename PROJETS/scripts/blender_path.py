"""Détection de Blender (Windows, Mac, puis PATH). Sans dépendance : utilisable par l'interface et les scripts."""
import glob
import os
import shutil
import sys

PATTERNS = {
    "win32": [r"C:\Program Files\Blender Foundation\Blender*\blender.exe"],
    "darwin": ["/Applications/Blender*.app/Contents/MacOS/Blender",
               "~/Applications/Blender*.app/Contents/MacOS/Blender"],
}


def find_blender() -> str | None:
    """Chemin de Blender (le numéro de version le plus élevé d'abord), ou None."""
    for pattern in PATTERNS.get(sys.platform, []):
        found = sorted(glob.glob(os.path.expanduser(pattern)), reverse=True)
        if found:
            return found[0]
    return shutil.which("blender")
