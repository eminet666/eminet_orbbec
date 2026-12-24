# -*- coding: utf-8 -*-
r"""
play_overlay.py - Lecteur du .bag (image couleur) avec les squelettes extraits superposés : brut et/ou nettoyé.
Lecture seule, fenêtre séparée (OpenCV). Le .bag est celui de l'extraction (clé source_bag du .npz) sauf --bag.

    python play_overlay.py --skel ..\captures\npx\skeleton_3d_NOM_yolo.npz
    python play_overlay.py --skel brut.npz --clean brut_clean.npz
    python play_overlay.py --bag ..\captures\bag\NOM.bag --skel brut.npz --png vue.png --frame 12   # image sans fenêtre

Cases à cocher (clic) sous l'image : squelette brut, squelette nettoyé, chaque identité.
Touches : Espace = lecture/pause ; ← → (ou , .) = image par image ; r = brut ; c = nettoyé ; 1 à 4 = identité ;
n = numéros d'identité ; + / - = vitesse ; q ou Échap = quitter. Barre en haut = position.
Brut : trait fin grisé ; nettoyé : trait plein. Point plein = profondeur mesurée, cercle vide = prédite.
"""
# --- la racine scripts\ (orbbec_core...) doit être sur sys.path ---
import os as _os, sys as _sys
ROOT_DIR = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
if ROOT_DIR not in _sys.path:
    _sys.path.insert(0, ROOT_DIR)
# ------------------------------------------------------------------
import argparse, os, sys, time
import numpy as np
import cv2

BONES = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24), (23, 25), (25, 27),
         (27, 29), (29, 31), (27, 31), (24, 26), (26, 28), (28, 30), (30, 32), (28, 32), (0, 7), (0, 8),
         (15, 17), (15, 19), (15, 21), (16, 18), (16, 20), (16, 22)]
DOTS = [0] + list(range(11, 33))
PALETTE = [(60, 76, 231), (113, 204, 46), (219, 152, 52), (15, 196, 241), (182, 89, 155)]     # BGR, une couleur par identité
GREY = (139, 116, 100)
WIN = "Bag + squelettes"


class Skel:
    """Un .npz squelette v2 : positions 3D (repère caméra couleur dé-distordue) projetées sur l'image."""

    def __init__(self, path: str, label: str):
        d = np.load(path, allow_pickle=False)
        if "kind" in d.files and str(d["kind"]) != "skeleton3d":
            raise ValueError(f"{os.path.basename(path)} n'est pas un squelette")
        self.path, self.label = path, label
        self.J = d["joints"].astype(np.float64)
        self.pres = d["present"].astype(bool)
        self.meas = d["measured"].astype(bool) if "measured" in d.files else np.ones(self.J.shape[:3], bool)
        self.t = d["t"].astype(np.float64) + (float(d["t_offset"]) if "t_offset" in d.files else 0.0)   # temps absolu dans le .bag
        self.fps = float(d["fps"]) if "fps" in d.files else 30.0
        self.pid = d["person_ids"] if "person_ids" in d.files else np.arange(1, self.J.shape[1] + 1)
        self.fx, self.fy, self.cx, self.cy = [float(v) for v in d["intrinsics"]]
        self.size = tuple(float(v) for v in d["image_size"])
        self.source_bag = str(d["source_bag"]) if "source_bag" in d.files else ""

    def nearest(self, t_abs: float):
        i = int(np.argmin(np.abs(self.t - t_abs)))
        return i if abs(self.t[i] - t_abs) <= 1.5 / max(self.fps, 1.0) else None


def find_bag(arg_bag, skels):
    if arg_bag:
        return arg_bag
    for s in skels:
        cands = [s.source_bag, os.path.join(ROOT_DIR, "..", "captures", "bag", os.path.basename(s.source_bag.replace("\\", "/")))]
        for c in cands:
            if c and os.path.isfile(c):
                return c
    return None


def load_frames(bag_path, width=960, progress=True):
    """Images couleur dé-distordues, réduites à `width` px et compressées (JPEG) : [(t_abs, octets)]."""
    from orbbec_core.bag_reader import BagReader
    from orbbec_core.calib import Calibration
    bag = BagReader(bag_path)
    cal = Calibration.from_bag(bag)
    if not cal.has_color:
        raise ValueError("Ce .bag ne contient pas de flux couleur calibré.")
    n_est = bag.info.streams["color"].count
    out, last = [], 0.0
    for i, fr in enumerate(bag.iter_frames(color=True, depth=False)):
        if fr.color_bgr is None:
            continue
        img = cal.undistort_color(fr.color_bgr)
        h = int(round(img.shape[0] * width / img.shape[1]))
        ok, buf = cv2.imencode(".jpg", cv2.resize(img, (width, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
        out.append((float(fr.t), buf.tobytes()))
        if progress and time.time() - last > 0.5:
            last = time.time()
            print(f"\rChargement du .bag : {i + 1}/{n_est}".ljust(60), end="", flush=True)
    if progress:
        print(f"\rChargement du .bag : {len(out)} images".ljust(60))
    return out, float(bag.info.streams["color"].fps or 30.0)


def draw_skel(img, s: Skel, t_abs, muted: bool, thick: int, show_ids: bool, pid_on=None):
    i = s.nearest(t_abs)
    if i is None:
        return
    k = img.shape[1] / s.size[0]
    for p in range(s.J.shape[1]):
        if not s.pres[i, p]:
            continue
        pid = int(s.pid[p])
        if pid_on is not None and not pid_on.get(pid, True):
            continue
        col = PALETTE[(pid - 1) % len(PALETTE)]
        if muted:
            col = tuple(int(0.45 * c + 0.55 * g) for c, g in zip(col, GREY))
        J = s.J[i, p]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = (s.fx * J[:, 0] / J[:, 2] + s.cx) * k
            v = (s.fy * J[:, 1] / J[:, 2] + s.cy) * k
        ok = np.isfinite(u) & np.isfinite(v) & (J[:, 2] > 0.2) & (np.abs(u) < 1e5) & (np.abs(v) < 1e5)
        for a, b in BONES:
            if ok[a] and ok[b]:
                cv2.line(img, (int(u[a]), int(v[a])), (int(u[b]), int(v[b])), col, thick, cv2.LINE_AA)
        for j in DOTS:
            if ok[j]:
                cv2.circle(img, (int(u[j]), int(v[j])), 4 if s.meas[i, p, j] else 3, col, -1 if s.meas[i, p, j] else 1, cv2.LINE_AA)
        if show_ids and ok[0]:
            cv2.putText(img, f"#{pid}", (int(u[0]) - 12, int(v[0]) - 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2, cv2.LINE_AA)


PANEL_BG, ROW_H, BOX = (43, 31, 26), 30, 16


def panel_items(skels, pids):
    """Cases du panneau : ("src", indice, libellé, couleur) pour chaque squelette, ("pid", numéro, libellé, couleur) pour chaque identité."""
    items = [("src", j, sk.label, (230, 230, 230)) for j, sk in enumerate(skels)]
    items += [("pid", pid, f"identité {pid}", PALETTE[(pid - 1) % len(PALETTE)]) for pid in pids]
    return items


def draw_panel(width, items, state):
    """Bande de cases à cocher sous l'image (passe à la ligne si trop large). Renvoie (image, [(x0, y0, x1, y1, type, clé)])."""
    pos, rows, x = [], 1, 8
    for kind, key, label, col in items:
        w = BOX + 8 + cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0][0] + 26
        if x + w > width and x > 8:
            rows, x = rows + 1, 8
        pos.append((x, rows - 1, w))
        x += w
    panel = np.full((rows * ROW_H + 4, width, 3), PANEL_BG, np.uint8)
    rects = []
    for (kind, key, label, col), (x, r, w) in zip(items, pos):
        y = r * ROW_H + 8
        on = state[(kind, key)]
        cv2.rectangle(panel, (x, y), (x + BOX, y + BOX), col, 2)
        if on:
            cv2.rectangle(panel, (x + 4, y + 4), (x + BOX - 4, y + BOX - 4), col, -1)
        cv2.putText(panel, label, (x + BOX + 8, y + BOX - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (241, 245, 249) if on else (139, 116, 100), 1, cv2.LINE_AA)
        rects.append((x, y - 6, x + w, y + BOX + 6, kind, key))
    return panel, rects


def compose(frames, idx, skels, flags, pid_on, show_ids, bag_name):
    """Image + panneau de cases. Renvoie (image, zones cliquables en coordonnées de l'image finale)."""
    t_abs, buf = frames[idx]
    img = cv2.imdecode(np.frombuffer(buf, np.uint8), cv2.IMREAD_COLOR)
    compare = len(skels) > 1
    for s, on in zip(skels, flags):
        if on:
            raw = s.label == "brut"
            draw_skel(img, s, t_abs, muted=compare and raw, thick=1 if (compare and raw) else 2, show_ids=show_ids, pid_on=pid_on)
    cv2.rectangle(img, (0, 0), (img.shape[1], 26), (20, 21, 28), -1)
    cv2.putText(img, f"{bag_name}  image {idx}/{len(frames) - 1}  t = {t_abs - frames[0][0]:.2f} s", (8, 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (241, 245, 249), 1, cv2.LINE_AA)
    state = {("src", j): on for j, on in enumerate(flags)}
    state.update({("pid", pid): on for pid, on in pid_on.items()})
    panel, rects = draw_panel(img.shape[1], panel_items(skels, sorted(pid_on)), state)
    h = img.shape[0]
    return np.vstack([img, panel]), [(x0, y0 + h, x1, y1 + h, kind, key) for x0, y0, x1, y1, kind, key in rects]


def play(frames, fps, skels, bag_name):
    n = len(frames)
    st = dict(pos=0.0, playing=False, speed=1.0, ids=True, lock=False, rects=[])
    flags = [True] * len(skels)
    pid_on = {int(p): True for sk in skels for p in sk.pid}

    def toggle(kind, key):
        if kind == "src":
            flags[key] = not flags[key]
        else:
            pid_on[key] = not pid_on[key]

    def on_mouse(event, x, y, _f, _p):
        if event == cv2.EVENT_LBUTTONDOWN:
            for x0, y0, x1, y1, kind, key in st["rects"]:
                if x0 <= x <= x1 and y0 <= y <= y1:
                    toggle(kind, key)
                    return
    cv2.namedWindow(WIN, cv2.WINDOW_AUTOSIZE)

    def on_bar(v):
        if not st["lock"]:
            st["pos"], st["playing"] = float(v), False

    cv2.createTrackbar("image", WIN, 0, max(1, n - 1), on_bar)
    cv2.setMouseCallback(WIN, on_mouse)
    last = time.perf_counter()
    while True:
        now = time.perf_counter()
        if st["playing"]:
            st["pos"] += (now - last) * st["speed"] * fps
            if st["pos"] >= n:
                st["pos"] %= n
        last = now
        idx = min(n - 1, max(0, int(st["pos"])))
        st["lock"] = True
        cv2.setTrackbarPos("image", WIN, idx)
        st["lock"] = False
        frame_img, st["rects"] = compose(frames, idx, skels, flags, pid_on, st["ids"], bag_name)
        cv2.imshow(WIN, frame_img)
        k = cv2.waitKeyEx(15)
        if cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1 or k in (27, ord("q")):
            break
        if k == ord(" "):
            st["playing"] = not st["playing"]
        elif k in (2424832, 65361, ord(",")):             # ← (Windows, Linux) ou ,
            st["playing"], st["pos"] = False, max(0, idx - 1)
        elif k in (2555904, 65363, ord(".")):             # →
            st["playing"], st["pos"] = False, min(n - 1, idx + 1)
        elif k in (ord("r"), ord("c")):
            label = "brut" if k == ord("r") else "nettoyé"
            for j, sk in enumerate(skels):
                if sk.label == label:
                    toggle("src", j)
        elif ord("1") <= k <= ord("9") and (k - ord("0")) in pid_on:
            toggle("pid", k - ord("0"))
        elif k == ord("n"):
            st["ids"] = not st["ids"]
        elif k in (ord("+"), ord("=")):
            st["speed"] = min(4.0, st["speed"] * 2)
        elif k in (ord("-"), ord("_")):
            st["speed"] = max(0.125, st["speed"] / 2)
    cv2.destroyAllWindows()


def main() -> int:
    ap = argparse.ArgumentParser(description="Lecteur du .bag avec squelettes superposés")
    ap.add_argument("--skel", default=None, help="Squelette brut (.npz)")
    ap.add_argument("--clean", default=None, help="Squelette nettoyé (_clean.npz)")
    ap.add_argument("--bag", default=None, help="Fichier .bag (défaut : celui de l'extraction, clé source_bag du .npz)")
    ap.add_argument("--png", default=None, help="Écrit une image au lieu d'ouvrir la fenêtre")
    ap.add_argument("--frame", type=int, default=0, help="Image à écrire avec --png")
    ap.add_argument("--width", type=int, default=960, help="Largeur d'affichage (px)")
    a = ap.parse_args()
    if not (a.skel or a.clean or a.bag):
        print("Erreur : indiquez --skel, --clean ou --bag.")
        return 2
    try:
        skels = ([Skel(a.skel, "brut")] if a.skel else []) + ([Skel(a.clean, "nettoyé")] if a.clean else [])
    except Exception as exc:
        print(f"Erreur : {exc}")
        return 2
    bag = find_bag(a.bag, skels)
    if not bag or not os.path.isfile(bag):
        print("Erreur : .bag introuvable" + (f" ({skels[0].source_bag})" if skels else "") + ". Indiquez-le avec --bag CHEMIN.")
        return 2
    try:
        frames, fps = load_frames(bag, a.width)
    except Exception as exc:
        print(f"Erreur : {exc}")
        return 2
    if not frames:
        print("Erreur : aucune image couleur dans ce .bag.")
        return 2
    name = os.path.basename(bag)
    print(f"{name} | " + " | ".join(f"{k.label} : {os.path.basename(k.path)}" for k in skels))
    if a.png:
        idx = min(max(0, a.frame), len(frames) - 1)
        pid_on = {int(p): True for sk in skels for p in sk.pid}
        cv2.imwrite(a.png, compose(frames, idx, skels, [True] * len(skels), pid_on, True, name)[0])
        print("Image écrite :", os.path.abspath(a.png))
        return 0
    play(frames, fps, skels, name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
