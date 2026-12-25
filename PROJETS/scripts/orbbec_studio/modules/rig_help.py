"""Bulles d'aide de l'onglet 3 (Rig) : widget et textes."""
import tkinter as tk

from ..theme import C_CONSOLE_BG, C_CONSOLE_FG


class Tip:
    """Bulle d'aide au survol (locale à l'onglet : theme.py / widgets.py sont partagés). `text` : chaîne ou fonction sans argument.
    Les liaisons sont ajoutées (add="+") : l'effet de survol des StudioButton est conservé."""

    def __init__(self, widget, text, delay=450):
        self.w, self.text, self.delay, self.tw, self.job = widget, text, delay, None, None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def _enter(self, _event=None):
        self._cancel()
        self.job = self.w.after(self.delay, self._show)

    def _show(self):
        self.job = None
        if self.tw is not None:
            return
        text = self.text() if callable(self.text) else self.text
        x, y = self.w.winfo_rootx() + 12, self.w.winfo_rooty() + self.w.winfo_height() + 4
        self.tw = tw = tk.Toplevel(self.w)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tk.Label(tw, text=text, justify=tk.LEFT, wraplength=420, bg=C_CONSOLE_BG, fg=C_CONSOLE_FG, relief=tk.SOLID, bd=1,
                 padx=8, pady=5, font=("Segoe UI", 9)).pack()

    def _leave(self, _event=None):
        self._cancel()
        if self.tw is not None:
            self.tw.destroy()
            self.tw = None

    def _cancel(self):
        if self.job is not None:
            self.w.after_cancel(self.job)
            self.job = None


TIPS = {
    "exe": "Chemin de blender.exe. Blender tourne en arrière-plan (sans fenêtre) pour construire le modèle animé, et en fenêtre pour "
           "« Ouvrir dans Blender ». Inutile pour l'export BVH.",
    "mode_model": "Transfère le mouvement sur un modèle riggé au format Mixamo (.fbx ou .blend). Les membres reprennent les directions "
                  "du danseur, la taille du modèle est conservée. Produit un .blend (+ .fbx / .glb en option).",
    "mode_mannequin": "Anime un mannequin simple généré aux proportions mesurées sur le danseur (gauche bleu, droite orange). "
                      "Sans modèle : pratique pour contrôler la capture.",
    "mode_bvh": "Écrit uniquement le mouvement : un fichier .bvh dans exports\\bvh, sans Blender. Squelette aux longueurs d'os du danseur, "
                "pour d'autres logiciels de mocap.",
    "combo": "Modèles trouvés dans assets\\3Dmodels (.fbx / .blend). Un rig Rigify perso : le vérifier, puis le normaliser (boutons ci-dessous).",
    "browse": "Choisir un modèle situé ailleurs.",
    "refresh": "Relire le dossier assets\\3Dmodels.",
    "person": "Numéro de la personne à animer (0 = la première) quand le squelette contient plusieurs corps. (--person)",
    "lift": "Relève toute la scène de ce montant, en mètres, pour recaler les pieds sur le sol. 0.05 = 5 cm (valeur utilisée avec Y_Bot). "
            "Vide = aucune correction. (--lift)",
    "cam": "Mannequin seulement : hauteur de l'objectif en mètres. Vide = valeur enregistrée dans le .npz. À renseigner si les pieds "
           "sortaient du cadre. (--camera-height)",
    "fbx": "Écrit aussi un .fbx dans exports\\fbx (Unity, Unreal, TouchDesigner). Le .blend est toujours produit. (--fbx)",
    "glb": "Écrit aussi un .glb dans exports\\glb. Le .blend est toujours produit. (--glb)",
    "adv": "Réglages rarement nécessaires. Les valeurs modifiées restent appliquées même repliées (le bouton l'indique).",
    "noscale": "Par défaut, les déplacements du bassin sont mis à l'échelle de la taille du modèle (jambe du modèle / jambe du danseur). "
               "Cochée : on garde la taille du danseur (le modèle peut glisser si les tailles diffèrent). (--no-scale)",
    "hand": "Multiplie la taille des mains du modèle (souvent trop grosses sur les personnages stylisés). 1.0 = inchangé, "
            "0.8 = 20 % plus petites. (--hand-scale)",
    "foot": "Idem pour les pieds : 1.0 = inchangé, 0.8 = 20 % plus petits. (--foot-scale)",
    "level": "Corrige l'inclinaison avant-arrière du haut du corps mesurée sur le clip (caméra légèrement penchée). "
             "La console indique l'inclinaison avant / après.",
    "pitch": "Degrés d'inclinaison avant à retirer. Vide = automatique (médiane du clip). Exemple : 5 pour redresser de 5°.",
    "check": "Diagnostic en lecture seule du modèle choisi : profil d'os reconnu, T-pose, orientation, échelle, maillage lié à "
             "l'armature, accessoires. Ne modifie aucun fichier.",
    "norm": "Convertit un rig Rigify généré (os DEF-*) en convention Mixamo (mixamorig:*). Écrit <nom>_mixamo.blend dans assets\\3Dmodels ; "
            "l'original n'est jamais modifié.",
}
