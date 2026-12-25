"""Onglet 3 : squelette nettoyé (.npz) -> .blend animé (mannequin ou modèle .fbx/.blend), via Blender en arrière-plan ; export BVH.

Mannequin : make_blend.py (npz_to_blend.py).  Modèle : make_model.py (npz_to_model.py, rig Mixamo par défaut).
Outils modèle : modeles3d\\check_model.py (diagnostic), modeles3d\\correct_model.py (normalisation Mixamo).  BVH : export_bvh.py.
Écrit dans le contexte : clé « bvh » (dernier .bvh exporté).
"""
import os
import tkinter as tk
from tkinter import filedialog, ttk

from ..module import Module
from ..paths import (DIR_CAPTURES_NPX, DIR_EXPORTS_BLEND, DIR_EXPORTS_BVH, DIR_MODELS, find_blender_executable,
                     list_files)
from ..theme import (BTN_BLUE, BTN_GREEN, BTN_GREY, StudioButton, labeled_entry, make_card, make_check, make_entry,
                     make_label, make_radio, make_row)
from ..widgets import FilePicker
from .rig_actions import RigActions
from .rig_help import TIPS, Tip


class RigModule(RigActions, Module):
    title = "3. Models 3D Rig (.blend / .fbx / .glb)"

    def _tip(self, widget, key_or_text):
        Tip(widget, TIPS.get(key_or_text, key_or_text))
        return widget

    def _labeled(self, row, text, var, width, tip):
        """labeled_entry + bulle d'aide sur l'étiquette et le champ."""
        labeled_entry(row, text, var, width)
        for w in row.winfo_children()[-2:]:
            self._tip(w, tip)

    def build(self, parent):
        self._last_blend = None
        box = tk.Frame(parent, bg=parent["bg"], padx=10, pady=8)
        box.pack(fill=tk.BOTH, expand=True)

        c = make_card(box, "Squelette nettoyé (_clean.npz)", "issu de l'onglet 2")
        FilePicker(c, self.ctx, "clean", DIR_CAPTURES_NPX, "*_clean.npz",
                   filetypes=[("Squelette nettoyé", "*_clean.npz"), ("Tous", "*.*")]).pack(fill=tk.X, pady=(2, 6))
        self.v_exe = tk.StringVar(value=find_blender_executable())
        r = make_row(c)
        self._tip(make_label(r, "Moteur Blender :"), "exe").pack(side=tk.LEFT)
        self._tip(make_entry(r, self.v_exe, width=60), "exe").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        StudioButton(r, "Parcourir...", self._browse_blender, color=BTN_GREY).pack(side=tk.LEFT)

        m = make_card(box, "Cible", "make_model.py / make_blend.py")
        self.v_mode = tk.StringVar(value="model")
        r = make_row(m)
        self._tip(make_radio(r, "Modèle (.fbx / .blend, rig Mixamo)", self.v_mode, "model", self._mode_changed), "mode_model").pack(side=tk.LEFT, padx=(0, 16))
        self._tip(make_radio(r, "Mannequin (sans modèle)", self.v_mode, "mannequin", self._mode_changed), "mode_mannequin").pack(side=tk.LEFT, padx=(0, 16))
        self._tip(make_radio(r, "Export BVH (sans Blender)", self.v_mode, "bvh", self._mode_changed), "mode_bvh").pack(side=tk.LEFT)
        self.v_model = tk.StringVar()
        self._models: dict[str, str] = {}
        r = make_row(m)
        make_label(r, "Modèle :").pack(side=tk.LEFT)
        self.combo = ttk.Combobox(r, textvariable=self.v_model, state="readonly", width=50)
        self.combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        self._tip(self.combo, "combo")
        self.btn_browse = StudioButton(r, "Parcourir...", self._browse_model, color=BTN_GREY)
        self.btn_browse.pack(side=tk.LEFT, padx=(0, 6))
        self._tip(self.btn_browse, "browse")
        self.btn_refresh = StudioButton(r, "↻", self._refresh_models, color=BTN_GREY)
        self.btn_refresh.pack(side=tk.LEFT)
        self._tip(self.btn_refresh, "refresh")

        o = make_card(box, "Options")
        self.v_person, self.v_lift, self.v_cam = tk.StringVar(value="0"), tk.StringVar(value="0.05"), tk.StringVar()
        self.v_noscale = tk.BooleanVar(value=False)
        self.v_hand, self.v_foot = tk.StringVar(value="1.0"), tk.StringVar(value="1.0")
        self.v_level, self.v_pitch = tk.BooleanVar(value=False), tk.StringVar()
        self.v_fbx, self.v_glb = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        r = make_row(o)
        self._labeled(r, "Personne (--person) :", self.v_person, 4, "person")
        self._labeled(r, "Décalage vertical (--lift, m) :", self.v_lift, 6, "lift")
        self.cam_entry = make_entry(r, self.v_cam, 6)
        self._tip(make_label(r, "Hauteur caméra (mannequin) :"), "cam").pack(side=tk.LEFT)
        self.cam_entry.pack(side=tk.LEFT, padx=(4, 14))
        self._tip(self.cam_entry, "cam")
        r = make_row(o)
        make_label(r, "Exports en plus du .blend :").pack(side=tk.LEFT, padx=(0, 8))
        self._tip(make_check(r, ".fbx (--fbx)", self.v_fbx), "fbx").pack(side=tk.LEFT, padx=(0, 10))
        self._tip(make_check(r, ".glb (--glb)", self.v_glb), "glb").pack(side=tk.LEFT)
        # options avancées : repliées par défaut (leurs valeurs restent appliquées même repliées ; le bouton signale « modifiées »)
        self.row_adv = make_row(o)
        self.btn_adv = StudioButton(self.row_adv, "▸ Options avancées", self._toggle_adv, color=BTN_GREY)
        self.btn_adv.pack(side=tk.LEFT)
        self._tip(self.btn_adv, "adv")
        self.adv = tk.Frame(o, bg=o["bg"])
        r = make_row(self.adv)
        self.chk_noscale = make_check(r, "Sans mise à l'échelle (--no-scale)", self.v_noscale)
        self.chk_noscale.pack(side=tk.LEFT)
        self._tip(self.chk_noscale, "noscale")
        r = make_row(self.adv)
        self._labeled(r, "Échelle mains (--hand-scale) :", self.v_hand, 5, "hand")
        self._labeled(r, "Échelle pieds (--foot-scale) :", self.v_foot, 5, "foot")
        make_label(r, "(modèle seulement ; 1.0 = inchangé, essayez 0.8)", dim=True).pack(side=tk.LEFT)
        r = make_row(self.adv)
        self._tip(make_check(r, "Redresser le haut du corps (inclinaison avant-arrière)", self.v_level), "level").pack(side=tk.LEFT, padx=(0, 10))
        self._labeled(r, "Valeur (°, vide = auto) :", self.v_pitch, 5, "pitch")
        for v in (self.v_noscale, self.v_level, self.v_hand, self.v_foot):
            v.trace_add("write", lambda *_: self._adv_label())
        r = make_row(o)
        self.btn_run = StudioButton(r, "▶ Générer le modèle animé", self.run, color=BTN_BLUE)
        self.btn_run.pack(side=tk.LEFT, padx=(0, 10))
        self._tip(self.btn_run, self._run_tip)
        self.btn_check = StudioButton(r, "Vérifier le modèle", self.check_model, color=BTN_GREY)
        self.btn_check.pack(side=tk.LEFT, padx=(0, 10))
        self._tip(self.btn_check, "check")
        self.btn_norm = StudioButton(r, "Normaliser (Mixamo)", self.normalize_model, color=BTN_BLUE)
        self.btn_norm.pack(side=tk.LEFT, padx=(0, 10))
        self._tip(self.btn_norm, "norm")
        self.btn_open = StudioButton(r, "Ouvrir dans Blender", self.open_result, color=BTN_GREEN)
        self.btn_open.pack(side=tk.LEFT)
        self._tip(self.btn_open, self._open_tip)

        self._refresh_models()
        self._mode_changed()
        self.v_model.trace_add("write", lambda *_: self._update_buttons())
        for event in ("clean_changed", "refresh"):
            self.ctx.on(event, self._update_buttons)

    def on_show(self):
        self._update_buttons()

    def _update_buttons(self, *_args):
        """Un bouton n'est actif que si ce qu'il lui faut existe."""
        mode, clean = self.v_mode.get(), self.ctx.get("clean")
        is_model = mode == "model"
        has_model = is_model and os.path.isfile(self._models.get(self.v_model.get(), ""))
        can_run = bool(clean) and os.path.isfile(clean) and (has_model or not is_model)
        folder, pattern = (DIR_EXPORTS_BVH, "*.bvh") if mode == "bvh" else (DIR_EXPORTS_BLEND, "*.blend")
        for button, usable in ((self.btn_run, can_run), (self.btn_check, has_model), (self.btn_norm, has_model),
                               (self.btn_open, bool(list_files(folder, pattern)))):
            button.configure(state=tk.NORMAL if usable else tk.DISABLED)

    # ------------------------------------------------------------------ bulles dépendant du mode
    def _run_tip(self):
        mode = self.v_mode.get()
        if mode == "bvh":
            return "Écrit le mouvement du squelette nettoyé en .bvh dans exports\\bvh (sans Blender). Le chemin est mémorisé pour les autres outils."
        if mode == "mannequin":
            return "Anime le mannequin avec le squelette nettoyé et écrit le .blend dans exports\\blend. Un seul traitement à la fois."
        return "Transfère le mouvement du squelette nettoyé sur le modèle choisi et écrit le .blend dans exports\\blend. Un seul traitement à la fois."

    def _open_tip(self):
        if self.v_mode.get() == "bvh":
            return "Ouvre le dossier exports\\bvh."
        return "Ouvre dans Blender le dernier .blend généré (sinon le plus récent d'exports\\blend) pour le vérifier. Espace = lecture de l'animation."

    # ------------------------------------------------------------------ options avancées repliables
    def _toggle_adv(self):
        if self.adv.winfo_manager():
            self.adv.pack_forget()
        else:
            self.adv.pack(fill=tk.X, after=self.row_adv)
        self._adv_label()

    def _adv_changed(self) -> bool:
        def off(var):
            try:
                return abs(float(var.get().strip().replace(",", ".")) - 1.0) > 1e-6
            except ValueError:
                return bool(var.get().strip())
        return bool(self.v_noscale.get() or self.v_level.get() or off(self.v_hand) or off(self.v_foot))

    def _adv_label(self):
        opened = bool(self.adv.winfo_manager())
        txt = ("▾ " if opened else "▸ ") + "Options avancées"
        if not opened and self._adv_changed():
            txt += " (modifiées)"
        self.btn_adv.configure(text=txt)

    # ------------------------------------------------------------------ modèles
    def _refresh_models(self):
        files = []
        for pat in ("*.fbx", "*.blend"):
            files += list_files(DIR_MODELS, pat)
        extra = {n: p for n, p in self._models.items() if os.path.isfile(p) and p not in files}
        self._models = {os.path.basename(p): p for p in files}
        self._models.update(extra)
        self.combo["values"] = list(self._models)
        if self.v_model.get() not in self._models:
            pref = next((n for n in self._models if n.lower().startswith("y_bot")), None)
            self.v_model.set(pref or next(iter(self._models), ""))

    def _browse_model(self):
        p = filedialog.askopenfilename(title="Modèle 3D", initialdir=DIR_MODELS if os.path.isdir(DIR_MODELS) else None,
                                       filetypes=[("Modèles", "*.fbx *.blend"), ("Tous", "*.*")])
        if p:
            p = os.path.normpath(p)
            self._models[os.path.basename(p)] = p
            self.combo["values"] = list(self._models)
            self.v_model.set(os.path.basename(p))

    def _browse_blender(self):
        p = filedialog.askopenfilename(title="Sélectionner blender.exe",
                                       filetypes=[("Blender", "blender.exe;blender"), ("Tous", "*.*")])
        if p:
            self.v_exe.set(p)

    def _mode_changed(self):
        mode = self.v_mode.get()
        model, mannequin = mode == "model", mode == "mannequin"
        self.combo.configure(state="readonly" if model else "disabled")
        for b in (self.btn_browse, self.btn_refresh):
            b.configure(state="normal" if model else "disabled")
        self.chk_noscale.configure(state="normal" if model else "disabled")
        self.cam_entry.configure(state="normal" if mannequin else "disabled")
        self.btn_run.configure(text="▶ Exporter en BVH" if mode == "bvh" else "▶ Générer le modèle animé")
        self.btn_open.configure(text="Ouvrir exports\\bvh" if mode == "bvh" else "Ouvrir dans Blender")
        self.v_lift.set("0.05" if model else "")        # mannequin : vide = valeur par défaut du script ; BVH : vide = 0
        self._update_buttons()
