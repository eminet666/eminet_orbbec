"""Carte « Créer le nuage » de l'onglet Nuages : .bag actif -> cloud_3d_*.npz (extract_cloud.py)."""
import os
import tkinter as tk
from tkinter import messagebox

from ..paths import DIR_CAPTURES_BAG, DIR_CAPTURES_NPX
from ..theme import BTN_BLUE, StudioButton, make_card, make_entry, make_label, make_row
from ..widgets import FilePicker, require_file


def cloud_name(bag: str, voxel: float, step: int) -> str:
    """Même nom que le défaut de cloud_extractor.py."""
    stem = os.path.splitext(os.path.basename(bag))[0]
    suffix = f"_vox{int(round(voxel))}mm" if voxel > 0 else "_full"
    return f"cloud_3d_{stem}{suffix}" + (f"_s{step}" if step > 1 else "") + ".npz"


class CreateCloudCard:
    def __init__(self, ctx, parent, num):
        """num : contrôle de saisie de l'onglet (texte, libellé, ...) -> texte validé ou None."""
        self.ctx, self.num = ctx, num
        c = make_card(parent, "Créer le nuage de points (.bag)", "extract_cloud.py", pady=(0, 6))
        self.picker = FilePicker(c, ctx, "bag", DIR_CAPTURES_BAG, "*.bag",
                                 filetypes=[("Captures", "*.bag"), ("Tous", "*.*")])
        self.picker.pack(fill=tk.X, pady=(2, 4))
        self.v_voxel, self.v_bg, self.v_step = tk.StringVar(value="10"), tk.StringVar(value="20"), tk.StringVar(value="1")
        self.v_start, self.v_end = tk.StringVar(value="0"), tk.StringVar(value="")
        r = make_row(c)
        for text, var in (("Voxel (mm) :", self.v_voxel), ("Trames de décor :", self.v_bg),
                          ("1 trame sur :", self.v_step), ("Début (s) :", self.v_start), ("Fin (s) :", self.v_end)):
            make_label(r, text).pack(side=tk.LEFT)
            make_entry(r, var, width=5).pack(side=tk.LEFT, padx=(4, 14))
        r = make_row(c)
        StudioButton(r, "▶ Créer le nuage", self.run, color=BTN_BLUE).pack(side=tk.LEFT, padx=(0, 12))
        make_label(r, "Le champ doit être vide pendant les trames de décor. Fin vide = fin du fichier.",
                   dim=True).pack(side=tk.LEFT)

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
