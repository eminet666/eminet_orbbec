"""Options avancées (repliées) de l'onglet 4 et repère « (modifiées) » sur un en-tête repliable."""
import tkinter as tk
from tkinter import ttk

from ..paths import find_blender_executable
from ..theme import (BTN_GREY, StudioButton, labeled_entry, make_check, make_entry, make_label,
                     make_radio, make_row)
from ..widgets import Collapsible

TITLE = "Options avancées"


def watch_modified(adv: Collapsible, variables):
    """Ajoute « (modifiées) » à l'en-tête quand une valeur repliée diffère de son défaut (elle reste appliquée)."""
    defaults = [v.get() for v in variables]

    def update(*_):
        changed = [v.get() for v in variables] != defaults
        adv._title = TITLE + (" (modifiées)" if changed else "")
        adv.set_open(adv.opened)

    for v in variables:
        v.trace_add("write", update)


def _heading(parent, text: str):
    make_label(parent, text, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill=tk.X, pady=(6, 0))


class CloudOptions:
    """Mixin de CloudModule : construit les réglages rares ; utilise self._browse_blender."""

    def _build_options(self, parent):
        self.v_target, self.v_fps = tk.StringVar(value="generic"), tk.StringVar(value="30")
        self.v_exe = tk.StringVar(value=find_blender_executable())
        self.v_shape, self.v_size, self.v_detail = tk.StringVar(value="cube"), tk.StringVar(value="0"), tk.StringVar(value="0")
        self.v_ratio, self.v_step, self.v_keep = tk.StringVar(value="0.25"), tk.StringVar(value="1"), tk.BooleanVar(value=False)
        self.v_color, self.v_tint, self.v_unlit = tk.StringVar(value="mono"), tk.StringVar(value="#e6e6e6"), tk.BooleanVar(value=False)
        self.v_center, self.v_ground, self.v_cam = tk.BooleanVar(value=True), tk.BooleanVar(value=True), tk.StringVar(value="")

        self.adv = Collapsible(parent, TITLE)
        self.adv.pack(fill=tk.X, pady=(4, 0))
        body = self.adv.body

        _heading(body, "Forme")
        r = make_row(body)
        make_radio(r, "Cube", self.v_shape, "cube").pack(side=tk.LEFT, padx=(0, 10))
        make_radio(r, "Sphère", self.v_shape, "sphere").pack(side=tk.LEFT, padx=(0, 18))
        labeled_entry(r, "Taille (mm, 0 = auto) :", self.v_size, 6)
        make_label(r, "Détail sphère (0 à 2) :").pack(side=tk.LEFT)
        ttk.Combobox(r, textvariable=self.v_detail, state="readonly", width=3, values=["0", "1", "2"]
                     ).pack(side=tk.LEFT, padx=(4, 0))

        _heading(body, "Densité")
        r = make_row(body)
        labeled_entry(r, "Ratio de points (0 à 1) :", self.v_ratio, 6)
        labeled_entry(r, "1 trame sur :", self.v_step, 4)
        make_check(r, "Garder le temps mort (sans personne)", self.v_keep).pack(side=tk.LEFT)

        _heading(body, "Couleur")
        r = make_row(body)
        make_radio(r, "Monochrome", self.v_color, "mono").pack(side=tk.LEFT, padx=(0, 6))
        make_entry(r, self.v_tint, width=9).pack(side=tk.LEFT, padx=(0, 18))
        make_radio(r, "Gris profondeur", self.v_color, "gray-depth").pack(side=tk.LEFT, padx=(0, 10))
        make_radio(r, "Gris hauteur", self.v_color, "gray-height").pack(side=tk.LEFT, padx=(0, 18))
        make_check(r, ".glb sans éclairage (unlit)", self.v_unlit).pack(side=tk.LEFT)

        _heading(body, "Position")
        r = make_row(body)
        make_check(r, "Recentrer (X et Z)", self.v_center).pack(side=tk.LEFT, padx=(0, 14))
        make_check(r, "Poser au sol (Y = 0)", self.v_ground).pack(side=tk.LEFT, padx=(0, 18))
        labeled_entry(r, "Hauteur caméra (m) :", self.v_cam, 6)
        make_label(body, "À renseigner si les pieds sortent du cadre ; vide = point le plus bas du nuage.",
                   dim=True, anchor="w").pack(fill=tk.X)

        _heading(body, "Blender (.fbx / .blend)")
        r = make_row(body)
        make_label(r, "Logiciel cible .fbx :").pack(side=tk.LEFT)
        ttk.Combobox(r, textvariable=self.v_target, state="readonly", width=14,
                     values=["generic", "unity", "unreal", "touchdesigner"]).pack(side=tk.LEFT, padx=(4, 14))
        labeled_entry(r, "Images/s :", self.v_fps, 4)
        make_label(r, "La cible n'ajuste que l'échelle : à vérifier à l'import.", dim=True).pack(side=tk.LEFT)
        r = make_row(body)
        make_label(r, "blender.exe :").pack(side=tk.LEFT)
        make_entry(r, self.v_exe, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        StudioButton(r, "Détecter", lambda: self.v_exe.set(find_blender_executable()), color=BTN_GREY
                     ).pack(side=tk.LEFT, padx=(0, 6))
        StudioButton(r, "Parcourir...", self._browse_blender, color=BTN_GREY).pack(side=tk.LEFT)

        watch_modified(self.adv, [self.v_target, self.v_fps, self.v_exe, self.v_shape, self.v_size, self.v_detail,
                                  self.v_ratio, self.v_step, self.v_keep, self.v_color, self.v_tint, self.v_unlit,
                                  self.v_center, self.v_ground, self.v_cam])
