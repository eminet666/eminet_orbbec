# -*- coding: utf-8 -*-
r"""
view_skeleton.py - Visionneuse 3D d'un squelette (.npz v2), brut et/ou nettoyé. Lecture seule, aucune écriture
(sauf --png). Fenêtre séparée : l'interface principale n'est pas bloquée.

    python view_skeleton.py ..\captures\npx\skeleton_3d_NOM_yolo.npz
    python view_skeleton.py brut.npz --other brut_clean.npz        # superposition brut (pointillé) / nettoyé (plein)
    python view_skeleton.py brut.npz --png vue.png --frame 12 --view side     # image sans fenêtre

Souris : glisser = tourner ; clic droit ou Maj+glisser = déplacer ; molette = zoom.
Clavier : Espace = lecture/pause ; ← → = image par image ; Début = vue de face.
Points pleins = profondeur mesurée par le capteur ; cercles vides = profondeur prédite (moins fiable).
Repère de la vue : X droite, Y devant (côté scène), Z haut ; le sol est à Z = 0 (hauteur de caméra du .npz).
"""
import argparse, os, sys, time
import numpy as np

LEVEL_UP = np.array([0.0, -1.0, 0.0])
BONES = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24), (23, 25), (25, 27),
         (27, 29), (29, 31), (27, 31), (24, 26), (26, 28), (28, 30), (30, 32), (28, 32), (0, 7), (0, 8),
         (15, 17), (15, 19), (15, 21), (16, 18), (16, 20), (16, 22)]
DOTS = [0] + list(range(11, 33))
COLORS = ["#ef4444", "#22c55e", "#3b82f6", "#eab308", "#d946ef"]
BG, GRID, GRID_MAJOR, TEXT, DIM = "#12151c", "#262d3d", "#3a4358", "#f1f5f9", "#94a3b8"
VIEWS = {"face": (0.0, 8.0), "side": (90.0, 8.0), "top": (0.0, 89.0)}      # (azimut°, élévation°)


def _mix(hex_a: str, hex_b: str, k: float) -> str:
    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(round(x * (1 - k) + y * k)) for x, y in zip(a, b))


# ------------------------------------------------------------------ données
class Seq:
    """Un .npz squelette v2 converti en repère « scène » (X droite, Y devant, Z haut, sol à Z = 0)."""

    def __init__(self, path: str):
        d = np.load(path, allow_pickle=False)
        if "kind" in d.files and str(d["kind"]) != "skeleton3d":
            raise ValueError(f"{os.path.basename(path)} n'est pas un squelette (kind = {d['kind']})")
        for k in ("joints", "present", "t"):
            if k not in d.files:
                raise ValueError(f"{os.path.basename(path)} : clé absente « {k} »")
        self.path, self.name = path, os.path.basename(path)
        self.is_clean = "_clean" in self.name.lower()
        J = d["joints"].astype(np.float64)
        self.pres = d["present"].astype(bool)
        self.t = d["t"].astype(np.float64)
        self.t0 = float(d["t_offset"]) if "t_offset" in d.files else 0.0
        self.fps = float(d["fps"]) if "fps" in d.files else 30.0
        self.pid = d["person_ids"] if "person_ids" in d.files else np.arange(1, J.shape[1] + 1)
        self.meas = d["measured"].astype(bool) if "measured" in d.files else np.ones(J.shape[:3], bool)
        plane = d["floor_plane"].astype(np.float64) if "floor_plane" in d.files else np.full(4, np.nan)
        up = d["up_vector"].astype(np.float64) if "up_vector" in d.files else np.full(3, np.nan)
        if not np.all(np.isfinite(up)):
            up = plane[:3] if np.all(np.isfinite(plane[:3])) else LEVEL_UP
        up = up / np.linalg.norm(up)
        self.cam_h = float(plane[3]) if np.isfinite(plane[3]) else 0.0
        ez = np.array([0.0, 0.0, 1.0])
        f = ez - (ez @ up) * up
        f /= np.linalg.norm(f)
        r = np.cross(f, up)
        R = np.stack([r, f, up])                      # lignes : droite, devant, haut (en repère caméra)
        self.W = J @ R.T
        self.W[..., 2] += self.cam_h                  # hauteur au-dessus du sol
        self.cam_pos = np.array([0.0, 0.0, self.cam_h])

    @property
    def n(self) -> int:
        return self.W.shape[0]

    def abs_t(self, i: int) -> float:
        return float(self.t[i] + self.t0)

    def nearest(self, abs_t: float):
        """Indice de la trame la plus proche de l'instant absolu abs_t (dans le .bag), None si trop éloignée."""
        ta = self.t + self.t0
        i = int(np.argmin(np.abs(ta - abs_t)))
        return i if abs(ta[i] - abs_t) <= 1.5 / max(self.fps, 1.0) else None


# ------------------------------------------------------------------ caméra et scène (sans Tk)
class Camera:
    def __init__(self):
        self.az, self.el, self.dist = 0.0, 8.0, 6.0
        self.target = np.array([0.0, 2.5, 1.0])

    def set_view(self, name: str):
        self.az, self.el = VIEWS[name]

    def frame(self, seq: Seq):
        P = seq.W[seq.pres]
        P = P[np.all(np.isfinite(P), axis=-1)] if P.size else P.reshape(0, 3)
        if len(P):
            self.target = np.median(P.reshape(-1, 3), axis=0)
            ext = float(np.max(np.ptp(P.reshape(-1, 3), axis=0)))
            self.dist = max(4.0, ext * 1.8 + 3.0)

    def basis(self):
        az, el = np.radians(self.az), np.radians(min(89.0, max(-89.0, self.el)))
        eye_dir = np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
        eye = self.target + self.dist * eye_dir
        fwd = -eye_dir
        right = np.cross(fwd, [0.0, 0.0, 1.0])
        right /= np.linalg.norm(right)
        upc = np.cross(right, fwd)
        return eye, fwd, right, upc

    def project(self, P, w: int, h: int):
        """P (...,3) -> (sx, sy, z). z <= 0.1 : derrière la caméra (à ne pas dessiner)."""
        eye, fwd, right, upc = self.basis()
        pc = np.asarray(P, np.float64) - eye
        x, y, z = pc @ right, pc @ upc, pc @ fwd
        f = 1.3 * min(w, h)
        with np.errstate(divide="ignore", invalid="ignore"):
            return w / 2 + f * x / z, h / 2 - f * y / z, z

    def pan(self, dx_px: float, dy_px: float, h: int):
        _, _, right, upc = self.basis()
        s = self.dist / (1.3 * h)
        self.target = self.target - right * dx_px * s + upc * dy_px * s


def build_scene(seqs, visible, pid_on, frame: int, cam: Camera, w: int, h: int):
    """Primitives à dessiner : ("L", x1, y1, x2, y2, couleur, épaisseur, dash) | ("D", x, y, r, couleur, plein)
    | ("T", x, y, texte, couleur, ancre). seqs[0] donne la ligne de temps ; les autres sont calées sur l'instant absolu."""
    prims = []
    tx, ty = cam.target[0], cam.target[1]
    span = 4.0
    g0x, g0y = np.floor(tx - span), np.floor(ty - span)
    for k in np.arange(0, 2 * span + 1.0):
        for axis in (0, 1):
            a = (g0x + k, g0y) if axis == 0 else (g0x, g0y + k)
            b = (g0x + k, g0y + 2 * span) if axis == 0 else (g0x + 2 * span, g0y + k)
            P = np.array([[a[0], a[1], 0.0], [b[0], b[1], 0.0]])
            sx, sy, z = cam.project(P, w, h)
            if np.all(z > 0.2):
                major = int((g0x + k) if axis == 0 else (g0y + k)) % 2 == 0
                prims.append(("L", sx[0], sy[0], sx[1], sy[1], GRID_MAJOR if major else GRID, 1, None))
    # caméra : repère de la position de l'objectif
    cp = seqs[0].cam_pos
    sx, sy, z = cam.project(np.array([cp, [cp[0], cp[1], 0.0]]), w, h)
    if np.all(z > 0.2):
        prims.append(("L", sx[0], sy[0], sx[1], sy[1], DIM, 1, (2, 3)))
        prims.append(("D", sx[0], sy[0], 4, DIM, True))
        prims.append(("T", sx[0] + 7, sy[0], "caméra", DIM, "w"))
    t_abs = seqs[0].abs_t(frame)
    compare = len(seqs) > 1
    for k, s in enumerate(seqs):
        if not visible[k]:
            continue
        i = frame if k == 0 else s.nearest(t_abs)
        if i is None:
            continue
        for p in range(s.W.shape[1]):
            pid = int(s.pid[p])
            if not pid_on.get(pid, True) or not s.pres[i, p]:
                continue
            base = COLORS[(pid - 1) % len(COLORS)]
            col = _mix(base, "#64748b", 0.5) if (compare and not s.is_clean) else base
            wd = 2 if (not compare or s.is_clean) else 1
            dash = (4, 3) if (compare and not s.is_clean) else None
            sx, sy, z = cam.project(s.W[i, p], w, h)
            ok = np.isfinite(sx) & np.isfinite(sy) & (z > 0.2)
            for a, b in BONES:
                if ok[a] and ok[b]:
                    prims.append(("L", sx[a], sy[a], sx[b], sy[b], col, wd, dash))
            for j in DOTS:
                if ok[j]:
                    prims.append(("D", sx[j], sy[j], 3 if s.meas[i, p, j] else 2.5, col, bool(s.meas[i, p, j])))
            if ok[0]:
                tag = f"#{pid}" + (" brut" if compare and not s.is_clean else " nettoyé" if compare else "")
                prims.append(("T", sx[0], sy[0] - 16, tag, col, "s"))
    return prims


# ------------------------------------------------------------------ rendu image (--png) et fenêtre
def render_png(seqs, frame, cam, out, w=1000, h=700):
    import cv2
    img = np.full((h, w, 3), [int(BG[i:i + 2], 16) for i in (5, 3, 1)], np.uint8)
    bgr = lambda c: tuple(int(c[i:i + 2], 16) for i in (5, 3, 1))
    visible = [True] * len(seqs)
    for p in build_scene(seqs, visible, {}, frame, cam, w, h):
        if p[0] == "L":
            if abs(p[1]) < 1e5 and abs(p[2]) < 1e5 and abs(p[3]) < 1e5 and abs(p[4]) < 1e5:
                cv2.line(img, (int(p[1]), int(p[2])), (int(p[3]), int(p[4])), bgr(p[5]), int(p[6]), cv2.LINE_AA)
        elif p[0] == "D":
            cv2.circle(img, (int(p[1]), int(p[2])), int(round(p[3])), bgr(p[4]), -1 if p[5] else 1, cv2.LINE_AA)
        else:
            (tw, _), _ = cv2.getTextSize(p[3], cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            x = int(p[1]) - (tw // 2 if p[5] == "s" else 0)
            cv2.putText(img, p[3], (x, int(p[2])), cv2.FONT_HERSHEY_SIMPLEX, 0.5, bgr(p[4]), 1, cv2.LINE_AA)
    cv2.putText(img, f"{seqs[0].name}  image {frame}/{seqs[0].n - 1}  t = {seqs[0].t[frame]:.2f} s", (10, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, bgr(TEXT), 1, cv2.LINE_AA)
    cv2.imwrite(out, img)


def run_window(seqs, cam):
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Visionneuse squelette 3D — " + " | ".join(s.name for s in seqs))
    root.geometry("1100x780")
    root.configure(bg=BG)
    cv = tk.Canvas(root, bg=BG, highlightthickness=0)
    bar = tk.Frame(root, bg="#1a1f2b", padx=8, pady=6)
    bar.pack(side=tk.BOTTOM, fill=tk.X)
    cv.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    main = seqs[0]
    st = dict(pos=0.0, playing=False, speed=1.0, last=time.perf_counter(), drag=None, dirty=True)
    visible = [tk.BooleanVar(value=True) for _ in seqs]
    loop = tk.BooleanVar(value=True)
    pid_vars = {}
    for s in seqs:
        for pid in s.pid:
            pid_vars.setdefault(int(pid), tk.BooleanVar(value=True))
    lbl = tk.StringVar()
    scale_lock = [False]

    def frame_idx():
        return min(main.n - 1, max(0, int(st["pos"])))

    def redraw():
        w, h = max(100, cv.winfo_width()), max(100, cv.winfo_height())
        cv.delete("all")
        for p in build_scene(seqs, [v.get() for v in visible], {k: v.get() for k, v in pid_vars.items()}, frame_idx(), cam, w, h):
            if p[0] == "L":
                if max(abs(p[1]), abs(p[2]), abs(p[3]), abs(p[4])) < 1e5:
                    cv.create_line(p[1], p[2], p[3], p[4], fill=p[5], width=p[6], dash=p[7] or ())
            elif p[0] == "D":
                r = p[3]
                cv.create_oval(p[1] - r, p[2] - r, p[1] + r, p[2] + r, fill=p[4] if p[5] else BG, outline=p[4])
            else:
                cv.create_text(p[1], p[2], text=p[3], fill=p[4], anchor=p[5], font=("Segoe UI", 9, "bold"))
        i = frame_idx()
        lbl.set(f"image {i}/{main.n - 1}   t = {main.t[i]:.2f} s")
        cv.create_text(10, 10, anchor="nw", fill=DIM, font=("Consolas", 9),
                       text="● mesuré   ○ prédit   |   glisser : tourner · clic droit : déplacer · molette : zoom")
        st["dirty"] = False

    def set_pos(v):
        st["pos"] = float(v)
        st["dirty"] = True

    def on_scale(v):
        if not scale_lock[0]:
            set_pos(v)

    scale = tk.Scale(bar, from_=0, to=max(1, main.n - 1), orient=tk.HORIZONTAL, showvalue=False, command=on_scale,
                     bg="#1a1f2b", fg=TEXT, troughcolor="#262d3d", highlightthickness=0, length=420)

    def toggle(_e=None):
        st["playing"] = not st["playing"]
        st["last"] = time.perf_counter()
        if st["playing"] and st["pos"] >= main.n - 1:
            st["pos"] = 0.0
        btn.configure(text="⏸" if st["playing"] else "▶")

    def step(d):
        st["playing"] = False
        btn.configure(text="▶")
        set_pos(min(main.n - 1, max(0, frame_idx() + d)))

    def view(name):
        cam.set_view(name)
        st["dirty"] = True

    def reset(_e=None):
        cam.set_view("face")
        cam.frame(main)
        st["dirty"] = True

    btn = tk.Button(bar, text="▶", width=3, command=toggle, bg="#3b82f6", fg="white", relief=tk.FLAT)
    btn.pack(side=tk.LEFT)
    scale.pack(side=tk.LEFT, padx=8)
    tk.Label(bar, textvariable=lbl, bg="#1a1f2b", fg=TEXT, font=("Consolas", 9), width=26).pack(side=tk.LEFT)
    sp = ttk.Combobox(bar, values=["0.25", "0.5", "1", "2"], width=4, state="readonly")
    sp.set("1")
    sp.bind("<<ComboboxSelected>>", lambda _e: st.update(speed=float(sp.get())))
    tk.Label(bar, text="vitesse", bg="#1a1f2b", fg=DIM).pack(side=tk.LEFT, padx=(8, 2))
    sp.pack(side=tk.LEFT)
    tk.Checkbutton(bar, text="boucle", variable=loop, bg="#1a1f2b", fg=TEXT, selectcolor="#262d3d",
                   activebackground="#1a1f2b", activeforeground=TEXT).pack(side=tk.LEFT, padx=6)
    for text, name in (("Face", "face"), ("Côté", "side"), ("Dessus", "top")):
        tk.Button(bar, text=text, command=lambda n=name: view(n), bg="#333842", fg="white", relief=tk.FLAT).pack(side=tk.LEFT, padx=2)
    row2 = tk.Frame(root, bg="#1a1f2b", padx=8, pady=2)
    row2.pack(side=tk.BOTTOM, fill=tk.X)
    if len(seqs) > 1:
        for k, s in enumerate(seqs):
            tk.Checkbutton(row2, text=("nettoyé" if s.is_clean else "brut") + f" ({s.name})", variable=visible[k],
                           command=lambda: st.update(dirty=True), bg="#1a1f2b", fg=TEXT, selectcolor="#262d3d",
                           activebackground="#1a1f2b", activeforeground=TEXT).pack(side=tk.LEFT, padx=6)
    for pid in sorted(pid_vars):
        tk.Checkbutton(row2, text=f"identité {pid}", variable=pid_vars[pid], command=lambda: st.update(dirty=True),
                       bg="#1a1f2b", fg=COLORS[(pid - 1) % len(COLORS)], selectcolor="#262d3d",
                       activebackground="#1a1f2b", activeforeground=TEXT).pack(side=tk.LEFT, padx=6)

    def press(e):
        st["drag"] = (e.x, e.y)

    def drag(e):
        if not st["drag"]:
            return
        dx, dy = e.x - st["drag"][0], e.y - st["drag"][1]
        st["drag"] = (e.x, e.y)
        if e.state & 0x0001 or e.state & 0x0400:          # Maj ou bouton droit
            cam.pan(dx, dy, max(100, cv.winfo_height()))
        else:
            cam.az -= dx * 0.4
            cam.el = min(89.0, max(-10.0, cam.el + dy * 0.4))
        st["dirty"] = True

    def wheel(e):
        cam.dist = min(40.0, max(1.0, cam.dist * (0.9 if e.delta > 0 else 1.1)))
        st["dirty"] = True

    cv.bind("<ButtonPress-1>", press)
    cv.bind("<ButtonPress-3>", press)
    cv.bind("<B1-Motion>", drag)
    cv.bind("<B3-Motion>", drag)
    cv.bind("<MouseWheel>", wheel)
    cv.bind("<Configure>", lambda _e: st.update(dirty=True))
    root.bind("<space>", toggle)
    root.bind("<Left>", lambda _e: step(-1))
    root.bind("<Right>", lambda _e: step(1))
    root.bind("<Home>", reset)

    def tick():
        now = time.perf_counter()
        if st["playing"]:
            st["pos"] += (now - st["last"]) * st["speed"] * main.fps
            if st["pos"] >= main.n:
                if loop.get():
                    st["pos"] %= main.n
                else:
                    st["pos"], st["playing"] = main.n - 1, False
                    btn.configure(text="▶")
            st["dirty"] = True
        st["last"] = now
        if st["dirty"]:
            scale_lock[0] = True
            scale.set(frame_idx())
            scale_lock[0] = False
            redraw()
        root.after(20, tick)

    tick()
    root.mainloop()


def main() -> int:
    ap = argparse.ArgumentParser(description="Visionneuse 3D d'un squelette (.npz v2)")
    ap.add_argument("npz")
    ap.add_argument("--other", default=None, help="Second .npz (brut ou nettoyé) superposé au premier, calé sur le temps du .bag")
    ap.add_argument("--png", default=None, help="Écrit une image au lieu d'ouvrir la fenêtre")
    ap.add_argument("--frame", type=int, default=0, help="Image à écrire avec --png")
    ap.add_argument("--view", choices=list(VIEWS), default="face")
    a = ap.parse_args()
    try:
        seqs = [Seq(a.npz)] + ([Seq(a.other)] if a.other else [])
    except Exception as exc:
        print(f"Erreur : {exc}")
        return 2
    cam = Camera()
    cam.frame(seqs[0])
    cam.set_view(a.view)
    print(f"{seqs[0].name} : {seqs[0].n} trames, {seqs[0].W.shape[1]} identité(s)"
          + (f" | superposé : {seqs[1].name} ({seqs[1].n} trames)" if len(seqs) > 1 else ""))
    if a.png:
        render_png(seqs, min(max(0, a.frame), seqs[0].n - 1), cam, a.png)
        print("Image écrite :", os.path.abspath(a.png))
        return 0
    run_window(seqs, cam)
    return 0


if __name__ == "__main__":
    sys.exit(main())
