"""Onglet 1 : choix du .bag actif, explorateur, lecteur (fenêtre séparée) et export des flux en vidéos .mp4."""
import os
import time
import tkinter as tk
from tkinter import messagebox

from ..file_explorer import FileExplorer
from ..module import Module
from ..paths import DIR_CAPTURES_BAG, find_latest_file
from ..theme import BTN_BLUE, C_BG_SUBCARD, C_TEXT, C_TEXT_MUTED, StudioButton, make_card, make_check, make_label, make_row
from ..widgets import FilePicker, require_file

FLUX = (("color", "RVB"), ("depth", "Depth"), ("ir", "IR"))


def bag_meta(path: str, _cache: dict = {}) -> tuple[str, set]:
    """(texte récapitulatif, flux présents) d'un .bag, lus par BagReader : le même lecteur que l'extraction et
    l'export, donc des flux cohérents avec ce qui sera réellement traité. Mis en cache (chemin, date, taille)."""
    st = os.stat(path)
    key = (path, st.st_mtime, st.st_size)
    if key in _cache:
        return _cache[key]
    try:
        from orbbec_core import BagReader
        info = BagReader(path).info
        parts = [os.path.basename(path), f"{info.size_mb:.1f} Mo", f"Durée : {info.duration:.1f} s"]
        for kind, label in FLUX:
            sm = info.streams.get(kind)
            if sm:
                parts.append(f"{label} : {sm.width}x{sm.height} @ {sm.fps:.0f} fps")
        parts.append(f"Compression : {info.compression.upper() if info.compression != 'none' else 'aucune'}")
        if not info.indexed:
            parts.append("non indexé")
        res = ("  |  ".join(parts), set(info.streams))
    except Exception as exc:                                 # fichier illisible : rien à extraire
        res = (f"{os.path.basename(path)}  |  lecture impossible : {exc}", set())
    _cache.clear()
    _cache[key] = res
    return res


class BagModule(Module):
    title = "1. Captures (.bag)"

    def build(self, parent):
        # La carte d'export est packée EN BAS d'abord : elle garde sa place, l'explorateur prend le reste.
        ex = make_card(parent, "Extraire les flux en vidéo (.mp4)", "export_streams.py",
                       side=tk.BOTTOM, padx=10, pady=(0, 10))
        r = make_row(ex)
        self._flux = {}
        for kind, label in FLUX:
            var = tk.BooleanVar(value=False)
            chk = make_check(r, label, var, command=self._update_extract)
            chk.configure(disabledforeground=C_TEXT_MUTED, state="disabled")     # activé si le flux existe
            chk.pack(side=tk.LEFT, padx=(0, 14))
            self._flux[kind] = (chk, var)
        self.btn_export = StudioButton(r, "▶ Extraire (.mp4)", self.extract_streams, color=BTN_BLUE)
        self.btn_export.pack(side=tk.LEFT, padx=(6, 12))
        make_label(r, "mp4v · Depth en couleurs (0,25–4,5 m) · IR en gris · fichiers à côté du .bag", dim=True).pack(side=tk.LEFT)

        card = make_card(parent, "Fichier .bag", DIR_CAPTURES_BAG, fill=tk.BOTH, expand=True, padx=10, pady=(10, 6))
        self.var_info = tk.StringVar(value="Aucun fichier .bag sélectionné")
        self.picker = FilePicker(card, self.ctx, "bag", DIR_CAPTURES_BAG, "*.bag",
                                 filetypes=[("ROSBAG Orbbec", "*.bag"), ("Tous", "*.*")],
                                 on_change=self._update_info,
                                 lead_buttons=[("▶ Lire", self.play, BTN_BLUE)])
        self.picker.pack(fill=tk.X, pady=(2, 6))
        info = tk.Frame(card, bg=C_BG_SUBCARD, padx=10, pady=7)
        info.pack(fill=tk.X)
        tk.Label(info, textvariable=self.var_info, bg=C_BG_SUBCARD, fg=C_TEXT,
                 font=("Consolas", 9)).pack(anchor="w")

        self.btn_play = next(w for w in self.picker.winfo_children()
                             if isinstance(w, StudioButton) and w.cget("text") == "▶ Lire")

        self.explorer = FileExplorer(card, self.ctx, "bag", DIR_CAPTURES_BAG, "*.bag", height=8)
        self.explorer.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        self._update_info(self.ctx.get("bag"))

    def on_show(self):
        self.picker.refresh()
        self.explorer.refresh()
        self._update_info(self.ctx.get("bag"))

    def _update_info(self, path: str):
        text, present = bag_meta(path) if path and os.path.isfile(path) else ("Aucun fichier .bag sélectionné", set())
        self.var_info.set(text)
        if not hasattr(self, "_flux"):                       # appelé pendant la construction du sélecteur
            return
        for kind, (chk, var) in self._flux.items():
            was_on = str(chk["state"]) == "normal"
            has = kind in present
            chk.configure(state="normal" if has else "disabled")
            if not has:
                var.set(False)
            elif not was_on:
                var.set(True)                                # flux nouvellement disponible : coché par défaut
        self._update_extract()
        if hasattr(self, "btn_play"):
            self.btn_play.configure(state="normal" if path and os.path.isfile(path) else "disabled")

    def _update_extract(self):
        """« Extraire » n'est actif que si au moins un flux est coché."""
        any_on = any(var.get() for _chk, var in self._flux.values())
        self.btn_export.configure(state="normal" if any_on else "disabled")

    def play(self):
        bag = self.ctx.get("bag")
        if not require_file(bag, "fichier .bag à lire"):
            return
        started = time.time()
        self.ctx.runner.spawn("orbbec_play_bag.py", [bag], on_exit=lambda rc: self._after_player(started))

    def extract_streams(self):
        bag = self.ctx.get("bag")
        if not require_file(bag, "fichier .bag à extraire"):
            return
        kinds = [k for k, (chk, var) in self._flux.items() if var.get() and str(chk["state"]) == "normal"]
        if not kinds:
            messagebox.showinfo("Extraire", "Cochez au moins un flux présent dans le .bag.")
            return
        stem = os.path.splitext(bag)[0]
        existing = [os.path.basename(f"{stem}_{k}.mp4") for k in kinds if os.path.exists(f"{stem}_{k}.mp4")]
        if existing and not messagebox.askyesno("Fichiers existants", "Remplacer ces fichiers ?\n\n" + "\n".join(existing)):
            return
        self.ctx.runner.launch("export_streams.py", [bag, "--streams", *kinds])

    def _after_player(self, started: float):
        """Fermeture du lecteur : si un *_trim_*.bag a été exporté pendant la session, le sélectionner."""
        latest = find_latest_file(DIR_CAPTURES_BAG, "*_trim_*.bag")
        self.ctx.emit("refresh")
        if latest and os.path.getmtime(latest) >= started:
            self.ctx.set("bag", latest)
