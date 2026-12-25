"""Actions de l'onglet 3 (Rig) : vérifier / normaliser le modèle, ouvrir le résultat, générer ou exporter."""
import os
import subprocess
import sys
from tkinter import messagebox

from ..paths import DIR_EXPORTS_BLEND, DIR_EXPORTS_BVH, DIR_MODELS, list_files, open_path_in_os
from ..widgets import require_file


class RigActions:
    """Mélangé à RigModule, qui fournit les variables d'interface et ctx."""

    # ------------------------------------------------------------------ diagnostic du modèle (lecture seule)
    def check_model(self):
        if self.v_mode.get() != "model":                    # garde-fou : ne dépend pas de l'état grisé du bouton
            messagebox.showinfo("Vérifier le modèle", "Disponible uniquement en mode « Modèle ».")
            return
        model = self._models.get(self.v_model.get(), "")
        if not require_file(model, "modèle .fbx / .blend"):
            return
        args = [os.path.abspath(model)]
        exe = self.v_exe.get().strip()
        if os.path.isfile(exe):
            args += ["--blender", exe]
        self.ctx.runner.launch(os.path.join("modeles3d", "check_model.py"), args)

    # ------------------------------------------------------------------ normalisation Mixamo (rig Rigify généré -> mixamorig:*)
    def normalize_model(self):
        if self.v_mode.get() != "model":
            messagebox.showinfo("Normaliser", "Disponible uniquement en mode « Modèle ».")
            return
        model = self._models.get(self.v_model.get(), "")
        if not require_file(model, "modèle .fbx / .blend"):
            return
        out = os.path.join(DIR_MODELS, os.path.splitext(os.path.basename(model))[0] + "_mixamo.blend")
        args = [os.path.abspath(model), "--out", out]
        exe = self.v_exe.get().strip()
        if os.path.isfile(exe):
            args += ["--blender", exe]
        self.ctx.runner.launch(os.path.join("modeles3d", "correct_model.py"), args, on_success=lambda: self._select_model(out))

    def _select_model(self, path):
        """Après normalisation : relit assets\\3Dmodels et sélectionne le modèle produit (s'il a été écrit)."""
        self._refresh_models()
        if os.path.isfile(path):
            self._models[os.path.basename(path)] = path
            self.combo["values"] = list(self._models)
            self.v_model.set(os.path.basename(path))

    # ------------------------------------------------------------------ ouvrir le résultat
    def _log(self, text, tag=None):
        log = getattr(self.ctx.runner, "log", None)
        if callable(log):
            log(text, tag)

    def open_result(self):
        """Modes Modèle / Mannequin : ouvre dans Blender (fenêtre) le dernier .blend généré. Mode BVH : ouvre exports\\bvh."""
        if self.v_mode.get() == "bvh":
            open_path_in_os(DIR_EXPORTS_BVH)
            return
        path = self._last_blend if self._last_blend and os.path.isfile(self._last_blend) else None
        if path is None:                                    # repli : le .blend le plus récent d'exports\blend
            files = list_files(DIR_EXPORTS_BLEND, "*.blend")
            path = max(files, key=os.path.getmtime) if files else None
        if path is None:
            messagebox.showinfo("Ouvrir dans Blender", "Aucun .blend généré pour l'instant : lancez d'abord « Générer le modèle animé ».")
            return
        exe = self.v_exe.get().strip()
        if not os.path.isfile(exe):
            messagebox.showwarning("Blender introuvable", "Indiquez blender.exe dans « Moteur Blender » (bouton Parcourir...).")
            return
        flags = (getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)) if sys.platform.startswith("win") else 0
        try:
            subprocess.Popen([exe, os.path.abspath(path)], creationflags=flags, close_fds=True)
        except OSError as exc:
            messagebox.showerror("Blender", f"Lancement impossible : {exc}")
            return
        self._log(f"\n$ {exe} {path}\n", "cmd")

    # ------------------------------------------------------------------ exécution
    def run(self):
        clean = self.ctx.get("clean")
        if not require_file(clean, "*_clean.npz (onglet 2)"):
            return
        for var, label in ((self.v_person, "Personne"), (self.v_lift, "Décalage vertical"), (self.v_cam, "Hauteur caméra"),
                           (self.v_hand, "Échelle mains"), (self.v_foot, "Échelle pieds"),
                           (self.v_pitch, "Redressement")):
            v = var.get().strip().replace(",", ".")
            if v:
                try:
                    float(v)
                except ValueError:
                    messagebox.showwarning("Valeur invalide", f"« {label} » doit être un nombre (reçu : {v!r}).")
                    return
        level = (self.v_pitch.get().strip().replace(",", ".") or "auto") if self.v_level.get() else None
        stem = os.path.splitext(os.path.basename(clean))[0].replace("_clean", "")
        person, lift = self.v_person.get().strip(), self.v_lift.get().strip().replace(",", ".")
        if self.v_mode.get() == "bvh":                      # export BVH : script numpy autonome, sans Blender
            suffix = f"_p{person}" if person not in ("", "0") else ""
            out = os.path.join(DIR_EXPORTS_BVH, f"{stem}{suffix}.bvh")
            args = [clean, "-o", out]
            if level:
                args += ["--pitch", level]
            if person:
                args += ["--person", person]
            if lift:
                args += ["--lift", lift]
            self.ctx.runner.launch("export_bvh.py", args, on_success=lambda: self.ctx.set("bvh", out))
            return
        env = {"ORBBEC_PITCH": level or ""}                 # lu par rigmotion.prepare ; "" = aucune correction (neutralise une variable héritée)
        args = [clean]
        exe = self.v_exe.get().strip()
        if os.path.isfile(exe):
            args += ["--blender", exe]
        if person:
            args += ["--person", person]
        if lift:
            args += ["--lift", lift]
        if self.v_fbx.get():
            args.append("--fbx")
        if self.v_glb.get():
            args.append("--glb")

        if self.v_mode.get() == "model":
            model = self._models.get(self.v_model.get(), "")
            if not require_file(model, "modèle .fbx / .blend"):
                return
            args += ["--model", os.path.abspath(model)]
            if self.v_noscale.get():
                args.append("--no-scale")
            for var, flag in ((self.v_hand, "--hand-scale"), (self.v_foot, "--foot-scale")):
                v = var.get().strip().replace(",", ".")
                if v and abs(float(v) - 1.0) > 1e-6:
                    args += [flag, v]
            blend = os.path.join(DIR_EXPORTS_BLEND, f"{stem}_{os.path.splitext(os.path.basename(model))[0]}.blend")   # nom écrit par npz_to_model.py
            self.ctx.runner.launch("make_model.py", args, env=env, on_success=lambda: self._remember_blend(blend))
        else:
            cam = self.v_cam.get().strip().replace(",", ".")
            if cam:
                args += ["--camera-height", cam]
            blend = os.path.join(DIR_EXPORTS_BLEND, f"{stem}.blend")                                                   # nom écrit par npz_to_blend.py
            self.ctx.runner.launch("make_blend.py", args, env=env, on_success=lambda: self._remember_blend(blend))

    def _remember_blend(self, path):
        self._last_blend = path
        self._update_buttons()
