r"""Onglet 4 : .bag -> nuages de points (carte cloud_create.py) -> animation 3D de petits objets (.glb).

Lance make_cloud.py (lanceur) -> modeles3d\cloud_builder.py. Sorties : exports\glb\, exports\fbx\, exports\blend\
(les options choisies figurent dans le nom du fichier). .fbx et .blend sont construits par Blender.
"""
import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox

from ..module import Module
from ..paths import DIR_CAPTURES_NPX, DIR_EXPORTS_BLEND, DIR_EXPORTS_FBX, DIR_EXPORTS_GLB, find_blender_executable, \
    find_latest_file, open_path_in_os
from ..scroll import ScrollArea
from ..theme import BTN_BLUE, BTN_GREEN, BTN_GREY, StudioButton, make_card, make_check, make_label, make_row
from ..widgets import FilePicker, require_file
from .cloud_create import CreateCloudCard
from .cloud_options import CloudOptions


class CloudModule(CloudOptions, Module):
    title = "4. Point Cloud (.glb / .fbx / .blend)"

    def build(self, parent):
        self.scroll = ScrollArea(parent, parent["bg"])          # contenu plus haut que la fenêtre : défilement
        box = tk.Frame(self.scroll.inner, bg=parent["bg"], padx=10, pady=8)
        box.pack(fill=tk.BOTH, expand=True)

        self.create = CreateCloudCard(self.ctx, box, self._num)

        c = make_card(box, "4B. Animation 3D", "make_cloud.py")
        self.picker = FilePicker(c, self.ctx, "seq", DIR_CAPTURES_NPX, "cloud_3d_*.npz",
                                 filetypes=[("Nuages NPZ", "*.npz"), ("Tous", "*.*")])
        self.picker.pack(fill=tk.X, pady=(2, 4))
        make_label(c, "Chaque point devient un petit cube ou une petite sphère, une trame à la fois.",
                   dim=True, anchor="w").pack(fill=tk.X)
        self.v_glb, self.v_fbx, self.v_blend = tk.BooleanVar(value=True), tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        r = make_row(c)
        make_check(r, ".glb (sans Blender)", self.v_glb).pack(side=tk.LEFT, padx=(0, 14))
        make_check(r, ".fbx (Blender)", self.v_fbx).pack(side=tk.LEFT, padx=(0, 14))
        make_check(r, ".blend (Blender)", self.v_blend).pack(side=tk.LEFT)
        make_label(c, ".fbx environ 7 fois plus lourd que .glb : ratio 0,03 à 0,1. Unreal n'importe pas son animation.",
                   dim=True, anchor="w").pack(fill=tk.X)
        self._build_options(c)
        r = make_row(c, pady=(8, 4))
        StudioButton(r, "▶ Générer l'animation", self.run, color=BTN_BLUE).pack(side=tk.LEFT, padx=(0, 10))
        StudioButton(r, "Estimer la taille", self.estimate, color=BTN_GREY).pack(side=tk.LEFT, padx=(0, 18))
        StudioButton(r, "Ouvrir le dernier export", self.open_last, color=BTN_GREEN).pack(side=tk.LEFT)
        r = make_row(c)
        for text, folder in ((".glb", DIR_EXPORTS_GLB), (".fbx", DIR_EXPORTS_FBX), (".blend", DIR_EXPORTS_BLEND)):
            StudioButton(r, f"Dossier {text}", lambda f=folder: open_path_in_os(f), color=BTN_GREY).pack(side=tk.LEFT, padx=(0, 6))

    def on_show(self):
        self.scroll.enable_wheel()
        self.create.picker.refresh()
        self.picker.refresh()

    def on_hide(self):
        self.scroll.disable_wheel()

    # ------------------------------------------------------------------ commande
    @staticmethod
    def _num(text: str, label: str, lo=None, hi=None, integer=False, allow_empty=False):
        """Nombre avec virgule décimale acceptée ; renvoie son texte, '' si vide autorisé, None si invalide."""
        t = text.strip()
        if not t and allow_empty:
            return ""
        try:
            v = float(t.replace(",", "."))
            if integer and v != int(v):
                raise ValueError
        except ValueError:
            messagebox.showwarning("Valeur invalide", f"{label} : « {t} » n'est pas un nombre{' entier' if integer else ''}.")
            return None
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            messagebox.showwarning("Valeur invalide", f"{label} : valeur hors limites.")
            return None
        return str(int(v)) if integer else f"{v:g}"

    def _args(self, dry_run: bool):
        npz = self.ctx.get("seq")
        if not require_file(npz, "nuage cloud_3d_*.npz (créez-le ou choisissez-le)"):
            return None
        ratio = self._num(self.v_ratio.get(), "Ratio", 0.01, 1)
        step = self._num(self.v_step.get(), "1 trame sur", 1, integer=True)
        size = self._num(self.v_size.get(), "Taille (mm)", 0, allow_empty=True)
        cam = self._num(self.v_cam.get(), "Hauteur caméra", 0, allow_empty=True)
        if None in (ratio, step, size, cam):
            return None
        tint = self.v_tint.get().strip()
        if not re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", tint):
            messagebox.showwarning("Valeur invalide", "Couleur monochrome : format #RRGGBB attendu (ex. #e6e6e6).")
            return None
        if not (self.v_glb.get() or self.v_fbx.get() or self.v_blend.get()):
            messagebox.showwarning("Format requis", "Cochez au moins un format d'export (.glb, .fbx ou .blend).")
            return None
        fps = self._num(self.v_fps.get(), "Images/s", 1, 240, integer=True)
        if fps is None:
            return None
        args = [npz, "--shape", self.v_shape.get(), "--ratio", ratio, "--frame-step", step,
                "--color", self.v_color.get(), "--tint", tint if tint.startswith("#") else "#" + tint,
                "--center", "xz" if self.v_center.get() else "none"]
        if self.v_shape.get() == "sphere":
            args += ["--detail", self.v_detail.get()]
        if size and float(size) > 0:
            args += ["--size", size]
        if self.v_unlit.get():
            args.append("--unlit")
        if self.v_keep.get():
            args.append("--keep-empty")
        if not self.v_ground.get():
            args += ["--ground", "none"]
        elif cam:
            args += ["--camera-height", cam]                   # --ground auto -> camera
        for var, flag in ((self.v_glb, "--glb"), (self.v_fbx, "--fbx"), (self.v_blend, "--blend")):
            if var.get():
                args.append(flag)
        if self.v_fbx.get() or self.v_blend.get():
            exe = self.v_exe.get().strip()
            if not dry_run and not (exe and (os.path.isfile(exe) or shutil.which(exe))):
                self.adv.set_open(True)
                messagebox.showwarning("Blender introuvable",
                                       "Indiquez blender.exe (Options avancées, « Parcourir... ») pour .fbx / .blend.")
                return None
            args += ["--blender", exe, "--fps", fps, "--target", self.v_target.get()]
        if dry_run:
            args.append("--dry-run")
        return args

    def run(self):
        args = self._args(dry_run=False)
        if args:
            self.ctx.runner.launch("make_cloud.py", args)

    def estimate(self):
        args = self._args(dry_run=True)
        if args:
            self.ctx.runner.launch("make_cloud.py", args)

    def _browse_blender(self):
        opts = {"initialdir": r"C:\Program Files\Blender Foundation"} if os.path.isdir(r"C:\Program Files\Blender Foundation") else {}
        path = filedialog.askopenfilename(title="Sélectionner blender.exe", filetypes=[("Blender", "blender.exe;Blender;blender"),
                                          ("Exécutables", "*.exe"), ("Tous", "*.*")], **opts)
        if path:
            self.v_exe.set(os.path.normpath(path))

    def open_last(self):
        """Ouvre l'export le plus récent parmi .glb, .fbx et .blend."""
        cands = [f for f in (find_latest_file(DIR_EXPORTS_GLB, "*cloud_3d*.glb"), find_latest_file(DIR_EXPORTS_FBX, "*cloud_3d*.fbx"),
                             find_latest_file(DIR_EXPORTS_BLEND, "*cloud_3d*.blend")) if f]
        if cands:
            open_path_in_os(max(cands, key=os.path.getmtime))
        else:
            messagebox.showinfo("Aucun export", "Aucun export de nuage de points trouvé pour l'instant.")
