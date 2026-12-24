# -*- coding: utf-8 -*-
"""
tracks.py - Consolidation des identités.

Un traqueur (BoT-SORT) attribue un NOUVEL identifiant après une occlusion ou un croisement : 4 danseurs
peuvent produire 15 « personnes ». On recolle les fragments dans au plus `max_persons` identités stables,
selon la continuité spatiale (position du bassin en 3D) et temporelle. Les fragments courts ou peu
fiables (chaise, manteau détectés comme personne) sont écartés.

Filtre fantômes (option ghost_filter, désactivée par défaut) : un fragment qui ne bouge pas (bassin et membres)
alors qu'une autre personne bouge au même moment, ou dont la taille est irréaliste, est écarté AVANT l'attribution
des identités (sinon un mannequin pourrait occuper l'une des `max_persons` places).
Limite connue : une vraie personne immobile pendant que l'autre danse serait aussi écartée.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

GHOST_LIMBS = [13, 14, 15, 16, 25, 26, 27, 28]     # coudes, poignets, genoux, chevilles


@dataclass
class Fragment:
    raw_id: int
    frames: list[int] = field(default_factory=list)
    pos: list[np.ndarray] = field(default_factory=list)      # position du bassin (3,) en m
    conf: list[float] = field(default_factory=list)
    rel: list[np.ndarray] = field(default_factory=list)      # membres - bassin (8,3) m (pour le filtre fantômes)
    hgt: list[float] = field(default_factory=list)           # distance nez - chevilles (m), NaN si inconnue

    @property
    def first(self) -> int:
        return self.frames[0]

    @property
    def last(self) -> int:
        return self.frames[-1]


def track_features(joints: np.ndarray, conf: np.ndarray):
    """Caractéristiques d'une détection pour le filtre fantômes : (membres - bassin (8,3), distance nez-chevilles ou NaN)."""
    hip = 0.5 * (joints[23] + joints[24])
    rel = (joints[GHOST_LIMBS] - hip).astype(np.float32)
    hgt = float("nan")
    if conf[0] >= 0.3 and conf[27] >= 0.3 and conf[28] >= 0.3:
        hgt = float(np.linalg.norm(joints[0] - 0.5 * (joints[27] + joints[28])))
    return rel, hgt


def duplicate_ids(items: dict, hip_m: float = 0.25, joint_m: float = 0.15) -> set:
    """Identifiants bruts à écarter dans UNE trame : deux détections qui décrivent le même corps (le recadrage de B
    contient A et MediaPipe y retrouve A). items = {id: (joints (33,3) m, conf (33,), lm_px (33,2), bbox (x1,y1,x2,y2))}.
    Deux détections sont des doublons si les bassins sont à moins de hip_m et les articulations à moins de joint_m
    en moyenne. On écarte celle dont le bassin est le plus décentré dans sa propre boîte (c'est la boîte de l'autre
    personne) ; à égalité, celle de confiance moyenne la plus faible."""
    def off(tid):
        _, c, px, bb = items[tid]
        hip = 0.5 * (px[23] + px[24])
        cx, cy = 0.5 * (bb[0] + bb[2]), 0.5 * (bb[1] + bb[3])
        size = max(bb[2] - bb[0], bb[3] - bb[1], 1.0)
        return round(float(np.hypot(hip[0] - cx, hip[1] - cy) / size), 3), -float(np.mean(c))

    ids, drop = list(items), set()
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if a in drop or b in drop:
                continue
            ja, jb = np.asarray(items[a][0], np.float64), np.asarray(items[b][0], np.float64)
            d_hip = float(np.linalg.norm(0.5 * (ja[23] + ja[24]) - 0.5 * (jb[23] + jb[24])))
            d_joint = float(np.nanmean(np.linalg.norm(ja - jb, axis=1)))
            if d_hip < hip_m and d_joint < joint_m:
                drop.add(max((a, b), key=off))
    return drop


def build_fragments(observations: list[dict[int, tuple]]) -> dict[int, Fragment]:
    """observations[frame] = {raw_id: (pos3, conf)} ou (pos3, conf, (rel, hgt))."""
    frags: dict[int, Fragment] = {}
    for fi, obs in enumerate(observations):
        for rid, val in obs.items():
            pos, conf = val[0], val[1]
            f = frags.setdefault(rid, Fragment(rid))
            f.frames.append(fi)
            f.pos.append(np.asarray(pos, np.float64))
            f.conf.append(float(conf))
            if len(val) > 2 and val[2] is not None:
                f.rel.append(np.asarray(val[2][0], np.float64))
                f.hgt.append(float(val[2][1]))
    return frags


def _motion(f: Fragment):
    """(étendue du bassin en m, écart-type moyen des membres en m ou NaN si inconnu). L'étendue (percentiles 5-95 %)
    et non le trajet cumulé : le bruit de mesure s'additionne dans un trajet et ferait passer un mannequin pour mobile."""
    pos = np.array(f.pos)
    path = float(np.linalg.norm(np.percentile(pos, 95, axis=0) - np.percentile(pos, 5, axis=0))) if len(pos) > 1 else 0.0
    pose = float(np.nanmean(np.nanstd(np.array(f.rel), axis=0))) if len(f.rel) >= 2 else float("nan")
    return path, pose


def ghost_fragments(frags: dict[int, Fragment], fps: float = 30.0, static_path_m: float = 0.15,
                    static_pose_m: float = 0.03, h_min: float = 0.5, h_max: float = 2.1,
                    min_judge_s: float = 0.3) -> dict[int, str]:
    """Renvoie {raw_id: raison} pour les fragments qui ressemblent à un objet (manteau, mannequin) pris pour une personne.
    Critères : (a) immobile (trajet du bassin et membres) pendant qu'un AUTRE fragment, chevauchant dans le temps, bouge ;
    (b) distance nez-chevilles médiane hors de [h_min, h_max] m (3D, indépendante de la verticale)."""
    n_min = max(5, int(min_judge_s * fps))
    info = {}
    for rid, f in frags.items():
        if len(f.frames) < n_min:
            continue
        path, pose = _motion(f)
        info[rid] = (path, pose, path > static_path_m or (np.isfinite(pose) and pose > static_pose_m))
    out: dict[int, str] = {}
    for rid, (path, pose, active) in info.items():
        f = frags[rid]
        if not active and np.isfinite(pose):
            for oid, (_, _, oact) in info.items():
                o = frags[oid]
                if oid != rid and oact and o.first <= f.last and o.last >= f.first:
                    out[rid] = (f"immobile (étendue {path:.2f} m, membres ±{100 * pose:.1f} cm) "
                                f"pendant qu'une autre personne bouge")
                    break
        if rid not in out and f.hgt:
            h = np.array(f.hgt)
            if np.isfinite(h).sum() >= 3:
                med = float(np.nanmedian(h))
                if not (h_min <= med <= h_max):
                    out[rid] = f"distance nez-chevilles {med:.2f} m hors de {h_min}-{h_max} m"
    return out


def consolidate(frags: dict[int, Fragment], fps: float = 30.0, max_persons: int = 4,
                min_duration_s: float = 0.5, min_conf: float = 0.35, max_gap_s: float = 6.0,
                v_max: float = 3.0, d0: float = 0.6, ghost_filter: bool = False):
    """
    Renvoie (mapping raw_id -> numéro de personne 0..P-1, rapport dict).
    Un fragment est rattaché à la personne libre (aucun chevauchement temporel) dont la dernière position
    est la plus proche, si la distance reste plausible compte tenu du temps écoulé (v_max m/s + d0).
    Si les max_persons places sont prises, un fragment qui revient après plus de max_gap_s reprend la place libre
    la plus proche, sans limite de distance (deux identités peuvent alors s'échanger).
    ghost_filter : écarte d'abord les fragments « fantômes » (voir ghost_fragments).
    """
    ghosts = ghost_fragments(frags, fps) if ghost_filter else {}
    kept, dropped = [], []
    for f in sorted(frags.values(), key=lambda x: x.first):
        if f.raw_id in ghosts:
            dropped.append((f.raw_id, "fantôme : " + ghosts[f.raw_id]))
        elif len(f.frames) < max(2, int(min_duration_s * fps)) or float(np.mean(f.conf)) < min_conf:
            dropped.append((f.raw_id, "trop court ou peu fiable"))
        else:
            kept.append(f)

    slots: list[dict] = []
    mapping: dict[int, int] = {}
    for f in kept:
        best, best_cost = None, np.inf
        for si, s in enumerate(slots):
            if s["last"] >= f.first:
                continue                                        # chevauchement : autre personne
            gap = (f.first - s["last"]) / fps
            if gap > max_gap_s:
                continue
            dist = float(np.linalg.norm(f.pos[0] - s["pos"]))
            if dist > v_max * gap + d0:
                continue
            cost = dist + 0.3 * gap
            if cost < best_cost:
                best, best_cost = si, cost
        if best is None and len(slots) >= max_persons:
            # places toutes prises : après une longue absence (> max_gap_s), reprendre la place libre la plus proche
            away = [(float(np.linalg.norm(f.pos[0] - s["pos"])), si) for si, s in enumerate(slots)
                    if (f.first - s["last"]) / fps > max_gap_s]
            if away:
                best = min(away)[1]
        if best is None:
            if len(slots) < max_persons:
                slots.append(dict(last=f.last, pos=f.pos[-1]))
                mapping[f.raw_id] = len(slots) - 1
            else:
                dropped.append((f.raw_id, f"au-delà de {max_persons} personnes"))
        else:
            slots[best]["last"], slots[best]["pos"] = f.last, f.pos[-1]
            mapping[f.raw_id] = best
    report = dict(n_raw=len(frags), n_kept=len(kept), n_persons=len(slots), dropped=dropped)
    return mapping, report
