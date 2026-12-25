"""Carte « Créer le nuage » de l'onglet Nuages : .bag actif -> cloud_3d_*.npz (extract_cloud.py)."""
import os
import tkinter as tk
from tkinter import messagebox

from ..paths import DIR_CAPTURES_BAG, DIR_CAPTURES_NPX
from ..theme import BTN_BLUE, StudioButton, labeled_entry, make_card, make_label, make_row
from ..widgets import Collapsible, FilePicker, require_file
from .cloud_options import TITLE, watch_modified


def cloud_name(bag: str, voxel: float, step: int) -> str:
    """Même nom que le défaut de cloud_extractor.py."""
    stem = os.path.splitext(os.path.basename(bag))[0]
    suffix = f"_vox{int(round(voxel))}mm" if voxel > 0 else "_full"
    return f"cloud_3d_{stem}{suffix}" + (f"_s{step}" if step > 1 else "") + ".npz"


class CreateCloudCard:
    def __init__(self, ctx, parent, num):
        """num : contrôle de saisie de l'onglet (texte, libellé, ...) -> texte validé ou None."""
        self.ctx, self.num = ctx, num
        c = make_card(parent, "4A. Créer le nuage (.bag)", "extract_cloud.py", pady=(0, 6))
        self.picker = FilePicker(c, ctx, "bag", DIR_CAPTURES_BAG, "*.bag",
                                 filetypes=[("Captures", "*.bag"), ("Tous", "*.*")])
        self.picker.pack(fill=tk.X, pady=(2, 4))
        self.v_voxel, self.v_bg, self.v_step = tk.StringVar(value="10"), tk.StringVar(value="20"), tk.StringVar(value="1")
        self.v_start, self.v_end = tk.StringVar(value="0"), tk.StringVar(value="")
        r = make_row(c)
        labeled_entry(r, "Début (s) :", self.v_start, 6)
        labeled_entry(r, "Fin (s, vide = fin du fichier) :", self.v_end, 6)
        make_label(c, "Le champ doit être vide au début (trames de décor).", dim=True, anchor="w").pack(fill=tk.X)
        adv = Collapsible(c, TITLE)
        adv.pack(fill=tk.X, pady=(4, 0))
        r = make_row(adv.body)
        labeled_entry(r, "Voxel (mm) :", self.v_voxel, 5)
        labeled_entry(r, "Trames de décor :", self.v_bg, 5)
        labeled_entry(r, "1 trame sur :", self.v_step, 5)
        watch_modified(adv, [self.v_voxel, self.v_bg, self.v_step])
        r = make_row(c, pady=(8, 2))
        StudioButton(r, "▶ Créer le nuage", self.run, color=BTN_BLUE).pack(side=tk.LEFT)

    def run(self):
        bag = self.ctx.get("bag")
        if not require_file(bag, "capture .bag"):
            return
        voxel = self.num(self.v_voxel.get(), "Voxel (mm)", 0)
        bg = self.num(self.v_bg.get(), "Trames de décor", 5, integer=True)
        step = self.num(self.v_step.get(), "1 trame sur", 1, integer=True)
        start = self.num(self.v_start.get(), "Début (s)", 0)
        end = self.num(self.v_end.get(), "Fin (s)", 0, allow_empty=True)
        if None in (voxel, bg, step, start, end):
            return
        if end and float(end) <= float(start):
            messagebox.showwarning("Valeur invalide", "La fin doit être après le début.")
            return
        out = os.path.join(DIR_CAPTURES_NPX, cloud_name(bag, float(voxel), int(step)))
        if os.path.isfile(out) and not messagebox.askyesno(
                "Remplacer le nuage ?", f"{os.path.basename(out)} existe déjà.\nLe remplacer ?"):
            return
        args = [bag, "-o", out, "--voxel", voxel, "--bg-frames", bg, "--step", step, "--start", start]
        if end:
            args += ["--end", end]
        self.ctx.runner.launch("extract_cloud.py", args, on_success=lambda: self._done(out))

    def _done(self, out: str):
        self.ctx.emit("refresh")
        self.ctx.set("seq", out)
