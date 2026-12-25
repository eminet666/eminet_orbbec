# -*- coding: utf-8 -*-
"""
selftest_onglets.py - Vérifie statiquement que chaque onglet compile et appelle des scripts / options qui existent.

    python outils\\selftest_onglets.py                 # tous les onglets
    python outils\\selftest_onglets.py extract rig     # seulement ceux-là

Chaque conversation (partie) ne modifie QUE le bloc de son onglet dans TABS.
Pour l'intégrer à selftest.py : importer `run()` (renvoie le nombre d'échecs) et l'appeler.
"""
import os, py_compile, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # ...\scripts
MODULES = os.path.join(ROOT, "orbbec_studio", "modules")

# onglet -> (fichier module, [(script lancé par l'UI, fichier où chercher les options, options utilisées)])
TABS = {
    "bag": ("bag_module.py", [
        ("export_streams.py", "export_streams.py", ["--streams", "--out-dir", "mp4v", "COLORMAP_JET", "def depth_to_bgr", "def ir_to_bgr"]),
        ("export_streams.py", "bag_module.py", ["export_streams.py", "def extract_streams"]),
    ]),
    "extract": ("extract_module.py", [
        ("extract_skeleton.py", "extract_skeleton.py",
         ["--detector", "--max-persons", "--yolo-model", "--conf", "--start", "--end", "--step", "--camera-height", "--preview", "--rigid-fit", "--ghost-filter", "--dedupe"]),
        ("clean_skeleton.py", "clean_skeleton.py", ["--no-tpose", "--assume-level", "--cutoff-scale", "--camera-height", "--z-min", "--start", "--end"]),
        ("check_capture.py", "check_capture.py", ["--height", "--camera-height", "--soft-exit", "far_fraction", "DEPTH_MAX", "bone_stats", "def person_level", "def global_level", "verdict de la personne"]),
        ("extract_skeleton.py", "extract_module.py", ["--ghost-filter", "v_ghost", "--dedupe", "v_dedupe"]),
        ("check_capture.py", "widgets.py", ["class Collapsible", "class VerdictCard", "def parse_check_capture", "class CleanCard", "def parse_clean_skeleton"]),
        ("extract_skeleton.py", "tracks.py", ["def ghost_fragments", "def track_features", "ghost_filter", "def duplicate_ids"]),
        ("extract_skeleton.py", "extract.py", ["ghost_filter", "track_features", "dedupe", "duplicate_ids", "Aucune personne retenue"]),
        ("extract_skeleton.py", "detect.py", ["def model_ok", "def _download", ".part", "os.replace", "timeout="]),
        ("extract_skeleton.py", "calib.py", ["has_extrinsics"]),
        ("extract_skeleton.py", "extract.py", ["not cal.has_extrinsics"]),
        ("view_skeleton.py", "view_skeleton.py", ["--other", "--png", "def build_scene", "class Seq", "class Camera"]),
        ("view_skeleton.py", "extract_module.py", ["view_skeleton.py", "def run_view", "BTN_GREEN"]),
        ("play_overlay.py", "play_overlay.py", ["--skel", "--clean", "--bag", "--png", "def draw_skel", "class Skel", "source_bag", "def draw_panel", "def panel_items"]),
        ("play_overlay.py", "extract_module.py", ["play_overlay.py", "def run_play"]),
        ("check_tracks.py", "check_tracks.py", ["def diagnose", "FANTÔME PROBABLE", "DOUBLON PROBABLE", "JUMP_M", "STATIC_EXTENT_M"]),
    ]),
    "cloud": ("cloud_module.py", [
        ("extract_cloud.py", "cloud_extractor.py", ["BagReader", "--voxel", "--bg-frames", "--bg-threshold", "--start", "--end", "--step"]),
        ("extract_cloud.py", "cloud_create.py", ["extract_cloud.py", "class CreateCloudCard", "--bg-frames", "--end"]),
        ("make_cloud.py", "cloud_builder.py", ["--shape", "--ratio", "--frame-step", "--dry-run"]),
    ]),
    "rig": ("rig_module.py", [
        ("make_model.py", "make_model.py", ["--blender"]),
        ("make_model.py", os.path.join("modeles3d", "npz_to_model.py"),
         ["--model", "--person", "--lift", "--no-scale", "--fbx", "--glb", "--hand-scale", "--foot-scale", "--pitch", "--leg-pitch"]),
        ("export_bvh.py", "export_bvh.py", ["--person", "--lift", "--units", "--axes", "--smooth", "--no-trim", "--pitch", "--leg-pitch"]),
        (os.path.join("modeles3d", "check_model.py"), "check_model.py", ["--blender"]),
        (os.path.join("modeles3d", "correct_model.py"), "correct_model.py", ["--blender", "--out"]),
        ("make_blend.py", "make_blend.py", ["--blender"]),
        ("make_blend.py", os.path.join("modeles3d", "npz_to_blend.py"), ["--person", "--lift", "--camera-height", "--fbx", "--glb"]),
    ]),
}


def _text(source: str) -> str | None:
    """Texte du fichier à la racine ET de ses homonymes dans les sous-dossiers (lanceur + vraie implémentation)."""
    base, out = os.path.basename(source), []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("__pycache__", "outils")]
        if base in files:
            out.append(open(os.path.join(d, base), encoding="utf-8", errors="replace").read())
    return "\n".join(out) if out else None


def run(tabs=None) -> int:
    fails = 0

    def check(ok, msg):
        nonlocal fails
        print(("  OK     " if ok else "  ÉCHEC  ") + msg)
        fails += 0 if ok else 1

    names = [t for t in (tabs or TABS) if t in TABS]
    for t in (tabs or []):
        if t not in TABS:
            check(False, f"onglet inconnu : {t} (valides : {', '.join(TABS)})")

    print("Registre")
    try:
        py_compile.compile(os.path.join(MODULES, "registry.py"), doraise=True)
        check(True, "registry.py")
    except Exception as exc:
        check(False, f"registry.py : {exc}")

    for tab in names:
        module, expect = TABS[tab]
        print(f"Onglet {tab}")
        try:
            py_compile.compile(os.path.join(MODULES, module), doraise=True)
            check(True, f"compile {module}")
        except Exception as exc:
            check(False, f"{module} : {exc}")
        seen = set()
        for launcher, source, flags in expect:
            if launcher not in seen:
                seen.add(launcher)
                check(os.path.isfile(os.path.join(ROOT, launcher)), f"lanceur présent : {launcher}")
            text = _text(source)
            if text is None:
                check(False, f"fichier introuvable : {source}")
                continue
            for f in flags:
                check(f in text, f"{source} accepte {f}")
    return fails


if __name__ == "__main__":
    n = run(sys.argv[1:] or None)
    print(f"\n{'Tout est OK' if n == 0 else str(n) + ' échec(s)'}")
    sys.exit(1 if n else 0)
