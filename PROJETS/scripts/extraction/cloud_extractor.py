# -*- coding: utf-8 -*-
r"""cloud_extractor.py - .bag -> séquence de nuages de points 3D du corps en mouvement (.npz v2).

    python extract_cloud.py ..\captures\bag\clip.bag
    python extract_cloud.py clip.bag --voxel 8 --bg-frames 30 --step 2

Principe
  1. les N premières trames (--bg-frames) servent à mémoriser le décor fixe (médiane) : le champ doit être VIDE ;
  2. chaque trame suivante : pixels dont la profondeur diffère du décor -> nettoyage morphologique ->
     projection 3D avec les intrinsèques du .bag -> décimation par voxels (déterministe : pas de scintillement) ;
  3. écriture de captures\npx\cloud_3d_<bag>_vox<mm>mm.npz   (-o pour choisir un autre fichier).

Format .npz v2 (repère caméra Orbbec : X droite, Y bas, Z devant, mètres)
  version     int32       2
  kind        str         "cloud_sequence"
  points      (P, 3) f32  tous les points, trames mises bout à bout
  counts      (F,) i32    nombre de points de chaque trame (décalages = cumsum)
  timestamps  (F,) f64    secondes ; 0 = première trame conservée
  t_start     f64         position (s) de cette première trame dans le .bag
  fx fy cx cy width height   intrinsèques de la caméra de profondeur
  intrinsics_ok  bool     toujours True (le script s'arrête si les intrinsèques manquent)
  voxel_m     f32         taille de la grille de décimation (0 = aucune)
  bg_frames   int32       trames utilisées pour le décor
  source      str         nom du .bag
"""
import argparse
import os
import sys

import cv2
import numpy as np

try:                                   # la console de l'interface lit de l'UTF-8
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))      # ...\scripts\extraction
ROOT = os.path.dirname(HERE)                           # ...\scripts
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from orbbec_core.bag_reader import BagReader


# ---------------------------------------------------------------------------- environnement
def find_projets() -> str:
    env = os.environ.get("ORBBEC_PROJETS", "")
    if env and os.path.isdir(env):
        return os.path.abspath(env)
    cur = ROOT
    for _ in range(4):
        if os.path.isdir(os.path.join(cur, "captures", "bag")):
            return cur
        cur = os.path.dirname(cur)
    return os.path.dirname(ROOT)


# ---------------------------------------------------------------------------- traitement
def foreground_points(depth: np.ndarray, bg: np.ndarray, K, args) -> np.ndarray:
    """Points 3D (m) des pixels qui diffèrent du décor."""
    fx, fy, cx, cy = K
    valid = (depth > args.min_dist) & (depth < args.max_dist)
    diff = np.abs(depth.astype(np.int32) - bg.astype(np.int32))
    fg = valid & ((bg == 0) | (diff > args.bg_threshold))

    mask = fg.astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    if args.min_blob > 0:                              # supprime les petits îlots de bruit
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if n > 1:
            keep = np.zeros(n, dtype=bool)
            keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= args.min_blob
            mask = keep[labels].astype(np.uint8) * 255

    ys, xs = np.nonzero(mask)
    d = depth[ys, xs]
    ok = (d > args.min_dist) & (d < args.max_dist)     # la fermeture peut avoir comblé des trous (Z = 0)
    ys, xs, d = ys[ok], xs[ok], d[ok]
    if len(xs) == 0:
        return np.zeros((0, 3), dtype=np.float32)
    z = d.astype(np.float32) / 1000.0
    x = (xs.astype(np.float32) - cx) * z / fx
    y = (ys.astype(np.float32) - cy) * z / fy
    return np.column_stack([x, y, z])


def voxel_centroids(pts: np.ndarray, size: float) -> np.ndarray:
    """Un point par voxel (barycentre). Grille absolue et ordre fixe : même résultat d'une trame à l'autre."""
    if size <= 0 or len(pts) == 0:
        return pts.astype(np.float32)
    q = np.floor(pts.astype(np.float64) / size).astype(np.int64)
    q -= q.min(axis=0)
    dims = q.max(axis=0) + 1
    key = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]
    uniq, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    out = np.empty((len(uniq), 3), dtype=np.float64)
    for k in range(3):
        out[:, k] = np.bincount(inv, weights=pts[:, k], minlength=len(uniq)) / cnt
    return out.astype(np.float32)


# ---------------------------------------------------------------------------- programme
def main():
    ap = argparse.ArgumentParser(description="Séquence de nuages de points 3D du corps en mouvement (.npz v2)")
    ap.add_argument("bag")
    ap.add_argument("-o", "--output", default=None,
                    help="Fichier .npz de sortie (défaut : captures\\npx\\cloud_3d_<bag>_vox<mm>mm.npz)")
    ap.add_argument("--voxel", type=float, default=10.0, help="Taille de la grille de décimation (mm) ; 0 = aucune")
    ap.add_argument("--bg-frames", type=int, default=20, help="Trames initiales (champ vide) pour mémoriser le décor")
    ap.add_argument("--bg-threshold", type=float, default=120.0, help="Écart de profondeur au décor (mm)")
    ap.add_argument("--min-dist", type=float, default=400.0, help="Distance minimale (mm)")
    ap.add_argument("--max-dist", type=float, default=4500.0, help="Distance maximale (mm)")
    ap.add_argument("--min-blob", type=int, default=150, help="Taille minimale (pixels) d'un îlot ; 0 = pas de filtre")
    ap.add_argument("--start", type=float, default=0.0, help="Début (s), après la calibration du décor")
    ap.add_argument("--end", type=float, default=None, help="Fin (s) ; défaut : fin du fichier")
    ap.add_argument("--step", type=int, default=1, help="Garder 1 trame sur N")
    args = ap.parse_args()

    if not os.path.isfile(args.bag):
        sys.exit(f"Erreur : fichier .bag introuvable -> {args.bag}")
    if args.bg_frames < 5 or args.step < 1:
        sys.exit("Erreur : --bg-frames doit être >= 5 et --step >= 1.")
    vox_m = max(0.0, args.voxel) / 1000.0

    bag = BagReader(args.bag)
    info = bag.info.streams.get("depth")
    if info is None:
        sys.exit("Erreur : ce .bag ne contient pas de flux Depth.")
    if info.fx <= 0 or info.fy <= 0:
        sys.exit("Erreur : intrinsèques de la profondeur introuvables dans ce .bag.")
    K = (info.fx, info.fy, info.cx, info.cy)
    print(f"Lecture de {os.path.basename(args.bag)}, décor = {args.bg_frames} premières trames...", flush=True)

    bg, size_wh = None, (0, 0)
    bg_stack, kept, kept_t = [], [], []
    seen = 0
    for fr in bag.iter_frames(end=args.end, color=False, depth=True):
        depth = fr.depth_mm
        size_wh = (depth.shape[1], depth.shape[0])
        if bg is None:                                  # phase 1 : mémoriser le décor
            bg_stack.append(depth)
            if len(bg_stack) >= args.bg_frames:
                bg = np.median(np.stack(bg_stack), axis=0).astype(np.uint16)
                bg_stack.clear()
                print("Décor statique calibré.", flush=True)
            continue
        if fr.t < args.start:
            continue
        seen += 1
        if (seen - 1) % args.step:
            continue
        pts = voxel_centroids(foreground_points(depth, bg, K, args), vox_m)
        kept.append(pts)
        kept_t.append(fr.t)
        if len(kept) % 30 == 0:
            print(f"  trame {len(kept):5d} | t = {fr.t:6.2f} s | {len(pts):6d} points", flush=True)

    if bg is None:
        sys.exit(f"Erreur : le .bag contient moins de {args.bg_frames} trames Depth (décor non calibré).")
    if not kept:
        sys.exit("Erreur : aucune trame après la calibration du décor (vérifiez --start / --end).")

    t_bag = np.asarray(kept_t, dtype=np.float64)        # secondes depuis la 1re trame Depth
    ts = t_bag - t_bag[0]
    counts = np.array([len(p) for p in kept], dtype=np.int32)
    points = np.concatenate(kept).astype(np.float32) if counts.sum() else np.zeros((0, 3), dtype=np.float32)

    stem = os.path.splitext(os.path.basename(args.bag))[0]
    suffix = (f"_vox{int(round(args.voxel))}mm" if vox_m > 0 else "_full") + (f"_s{args.step}" if args.step > 1 else "")
    out = args.output or os.path.join(find_projets(), "captures", "npx", f"cloud_3d_{stem}{suffix}.npz")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    np.savez_compressed(
        out, version=np.int32(2), kind=np.array("cloud_sequence"), points=points, counts=counts,
        timestamps=ts, t_start=np.float64(t_bag[0]),
        fx=np.float64(K[0]), fy=np.float64(K[1]), cx=np.float64(K[2]), cy=np.float64(K[3]),
        width=np.int32(size_wh[0]), height=np.int32(size_wh[1]), intrinsics_ok=np.bool_(True),
        voxel_m=np.float32(vox_m), bg_frames=np.int32(args.bg_frames), source=np.array(os.path.basename(args.bag)))

    dur = float(ts[-1]) if len(ts) > 1 else 0.0
    print(f"Trames : {len(kept)} sur {dur:.2f} s | points/trame : moy {counts.mean():.0f}, "
          f"min {counts.min()}, max {counts.max()} | total {int(counts.sum())}")
    if len(ts) > 2:
        dts = np.diff(ts)
        med = float(np.median(dts))
        lost = int(np.sum(np.maximum(np.round(dts / med) - 1, 0))) if med > 0 else 0
        if lost:
            print(f"Avertissement : environ {lost} trame(s) absente(s) du .bag.")
    if np.median(counts) < 100:
        print("Avertissement : la plupart des trames ont très peu de points. Le champ était-il vide au début du .bag ? "
              "Sinon le corps est appris comme décor : augmentez --bg-frames ou découpez le .bag (onglet 1).")
    print(f"Nuage sauvegardé ({os.path.getsize(out) / 1e6:.1f} Mo) -> {out}")


if __name__ == "__main__":
    main()
