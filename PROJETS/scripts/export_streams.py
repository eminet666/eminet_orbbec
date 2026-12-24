# -*- coding: utf-8 -*-
"""
export_streams.py - Exporte les flux d'un .bag (Color, Depth, IR) en vidéos .mp4 séparées, même codec (mp4v).

    python export_streams.py ..\\captures\\bag\\test.bag
    python export_streams.py ..\\captures\\bag\\test.bag --streams color depth

Sorties (dans le dossier du .bag, ou --out-dir) : <nom>_color.mp4, <nom>_depth.mp4, <nom>_ir.mp4
  * les trois vidéos ont la même cadence et le même nombre de trames (couleur et IR appariées à la profondeur) ;
  * Depth : fausse couleur JET, échelle FIXE 250-4500 mm (comme le lecteur), pixels sans mesure en noir ;
  * IR : niveaux de gris, gain fixé une fois sur les premières trames (pas de variation de luminosité) ;
  * ce sont des vidéos à regarder : les mesures de distance exactes restent dans le .bag.
"""
import argparse
import os
import sys
from pathlib import Path

import cv2
import numpy as np

from orbbec_core import BagReader

DEPTH_MIN_MM, DEPTH_MAX_MM = 250, 4500      # identique à frame_decode.py (lecteur)
IR_SAMPLE = 15                              # trames qui fixent le gain de l'IR
KINDS = ("color", "depth", "ir")
ALIASES = {"rvb": "color", "rgb": "color", "couleur": "color", "profondeur": "depth"}


def depth_to_bgr(d: np.ndarray) -> np.ndarray:
    """Depth 16 bits (mm) -> fausse couleur à échelle fixe."""
    clipped = np.clip(d, DEPTH_MIN_MM, DEPTH_MAX_MM) - DEPTH_MIN_MM
    vis = cv2.convertScaleAbs(clipped, alpha=255.0 / (DEPTH_MAX_MM - DEPTH_MIN_MM))
    bgr = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
    bgr[d == 0] = 0
    return bgr


def ir_to_bgr(ir: np.ndarray, hi: float) -> np.ndarray:
    """IR 16 bits -> gris, gain constant (hi = valeur blanche)."""
    return cv2.cvtColor(cv2.convertScaleAbs(ir, alpha=255.0 / hi), cv2.COLOR_GRAY2BGR)


class VideoOut:
    """Écrit dans <nom>.tmp.mp4 puis renomme à la fin (pas de fichier tronqué sous le vrai nom)."""

    def __init__(self, final: Path, fps: float):
        self.final, self.fps, self.n = final, fps, 0
        self.tmp = final.with_name(final.stem + ".tmp.mp4")
        self.writer = None

    def write(self, img: np.ndarray):
        if self.writer is None:
            h, w = img.shape[:2]
            self.writer = cv2.VideoWriter(str(self.tmp), cv2.VideoWriter_fourcc(*"mp4v"), self.fps, (w, h))
            if not self.writer.isOpened():
                raise RuntimeError(f"Impossible d'écrire la vidéo : {self.tmp}")
        self.writer.write(img)
        self.n += 1

    def close(self, ok: bool):
        if self.writer is not None:
            self.writer.release()
        if ok and self.n and self.tmp.exists():
            os.replace(self.tmp, self.final)
        elif self.tmp.exists():
            self.tmp.unlink()


def export(bag_path: str, kinds: list[str], out_dir: Path) -> int:
    bag = BagReader(bag_path)
    present = bag.info.streams
    missing = [k for k in kinds if k not in present]
    for k in missing:
        print(f"Avertissement : flux {k} absent de ce .bag, ignoré.")
    kinds = [k for k in kinds if k in present]
    if not kinds:
        print("Erreur : aucun des flux demandés n'est présent dans ce .bag.")
        return 1

    ref = "depth" if "depth" in present else ("color" if "color" in present else "ir")
    fps = present[ref].fps or 30.0
    n_total = max(1, present[ref].count)
    stem = Path(bag_path).stem
    outs = {k: VideoOut(out_dir / f"{stem}_{k}.mp4", fps) for k in kinds}
    print(f"Export de {', '.join(kinds)} à {fps:.1f} fps (mp4v) -> {out_dir}")

    ir_buf: list[np.ndarray] = []
    ir_hi: float | None = None
    last_color = last_ir = None
    last_pct = -1
    ok = False

    def flush_ir():
        nonlocal ir_hi, ir_buf
        ir_hi = max(1.0, float(np.percentile(np.stack(ir_buf)[:, ::2, ::2], 99.5)))
        for im in ir_buf:
            outs["ir"].write(ir_to_bgr(im, ir_hi))
        ir_buf = []

    try:
        for i, fr in enumerate(bag.iter_frames(color="color" in kinds, depth="depth" in kinds, ir="ir" in kinds)):
            if "depth" in kinds and fr.depth_mm is not None:
                outs["depth"].write(depth_to_bgr(fr.depth_mm))
            if "color" in kinds:
                img = fr.color_bgr if fr.color_bgr is not None else last_color
                if img is None:
                    s = present["color"]
                    img = np.zeros((s.height, s.width, 3), np.uint8)
                last_color = img
                outs["color"].write(img)
            if "ir" in kinds:
                im = fr.ir if fr.ir is not None else last_ir
                if im is None:
                    s = present["ir"]
                    im = np.zeros((s.height, s.width), np.uint16)
                last_ir = im
                if ir_hi is None:
                    ir_buf.append(im)
                    if len(ir_buf) >= IR_SAMPLE:
                        flush_ir()
                else:
                    outs["ir"].write(ir_to_bgr(im, ir_hi))
            pct = int(100 * (i + 1) / n_total)
            if pct != last_pct and pct % 10 == 0:
                last_pct = pct
                print(f"  {pct:3d} %  trame {i + 1}/{n_total}")
        if ir_buf:
            flush_ir()
        if not any(o.n for o in outs.values()):
            print("Erreur : aucune trame exportée.")
            return 1
        ok = True
    except KeyboardInterrupt:
        print("Interrompu.")
        return 130
    except Exception as exc:
        print(f"Erreur : {exc}")
        return 1
    finally:
        for o in outs.values():
            o.close(ok)

    for k, o in outs.items():
        print(f"Export terminé : {o.final} ({o.final.stat().st_size / 1048576:.1f} Mo, {o.n} trames, {fps:.1f} fps, mp4v)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Exporte les flux d'un .bag Orbbec en vidéos .mp4 (mp4v)")
    ap.add_argument("bag")
    ap.add_argument("--streams", nargs="+", default=None,
                    help="color depth ir (défaut : tous ceux présents) ; virgules acceptées")
    ap.add_argument("--out-dir", default=None, help="Dossier de sortie (défaut : celui du .bag)")
    a = ap.parse_args()
    if not os.path.isfile(a.bag):
        print(f"Erreur : fichier introuvable -> {a.bag}")
        return 1
    if a.streams:
        kinds = [ALIASES.get(s.strip().lower(), s.strip().lower()) for t in a.streams for s in t.split(",") if s.strip()]
        bad = [k for k in kinds if k not in KINDS]
        if bad:
            print(f"Erreur : flux inconnu(s) {bad} (valides : {', '.join(KINDS)})")
            return 1
    else:
        kinds = list(KINDS)
    out_dir = Path(a.out_dir) if a.out_dir else Path(a.bag).resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    return export(a.bag, [k for k in KINDS if k in kinds], out_dir)


if __name__ == "__main__":
    sys.exit(main())
