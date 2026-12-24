# -*- coding: utf-8 -*-
r"""
check_tracks.py - Diagnostic des identités d'un squelette brut multi-personnes (lecture seule, aucune écriture).

    python check_tracks.py ..\captures\npx\skeleton_3d_NOM_yolo.npz

Par identité : présence, déplacement, saut maximal du bassin (permutation probable), taille estimée, activité du corps,
profondeur mesurée. Puis les paires : doublons (deux identités sur le même corps) et rapprochements.
Marque « FANTÔME PROBABLE » ce qui ne bouge pas alors qu'une autre personne bouge, ou dont la taille est irréaliste.
Sortie : 0 = aucune identité suspecte, 1 = au moins une suspecte (information, pas une erreur). 2 = fichier illisible.
"""
import argparse, os, sys
import numpy as np

LEVEL_UP = np.array([0.0, -1.0, 0.0])
JUMP_M = 0.5                  # saut du bassin entre deux trames consécutives (m) au-delà duquel on soupçonne une permutation
H_MIN, H_MAX = 1.0, 2.1       # taille plausible d'une personne (m)
STATIC_EXTENT_M = 0.15        # étendue du bassin (percentiles 5-95 %) sous laquelle une identité est « immobile » (m) ; le trajet cumulé ne sert pas : le bruit s'y additionne
STATIC_POSE_M = 0.03          # écart-type moyen des membres (par rapport au bassin) sous lequel le corps est « figé » (m)
DUP_HIP_M, DUP_JOINT_M = 0.25, 0.15
ARMS_LEGS = [13, 14, 15, 16, 25, 26, 27, 28]


def load(path):
    d = np.load(path, allow_pickle=False)
    if "kind" in d.files and str(d["kind"]) != "skeleton3d":
        raise ValueError(f"pas un squelette (kind = {d['kind']})")
    need = ["joints", "confidence", "present", "measured", "floor_plane", "fps"]
    miss = [k for k in need if k not in d.files]
    if miss:
        raise ValueError("clés absentes : " + ", ".join(miss))
    up = d["up_vector"] if "up_vector" in d.files and np.all(np.isfinite(d["up_vector"])) else LEVEL_UP
    pid = d["person_ids"] if "person_ids" in d.files else np.arange(1, d["joints"].shape[1] + 1)
    return dict(J=d["joints"].astype(np.float64), C=d["confidence"], pres=d["present"].astype(bool), M=d["measured"].astype(bool),
                plane=d["floor_plane"], fps=float(d["fps"]), up=np.asarray(up, np.float64), pid=pid)


def hip_of(J):
    return 0.5 * (J[:, 23] + J[:, 24])


def person_stats(S, p):
    J, C, M, pres = S["J"][:, p], S["C"][:, p], S["M"][:, p], S["pres"][:, p]
    hip = hip_of(J)
    ok = pres & np.all(np.isfinite(hip), axis=1)
    n = int(ok.sum())
    st = dict(n=n, frac=float(pres.mean()), dur=n / S["fps"])
    if n < 2:
        return st
    h = hip[ok]
    st["x"], st["z"] = float(np.median(h[:, 0])), float(np.median(h[:, 2]))
    st["path"] = float(np.linalg.norm(np.diff(h, axis=0), axis=1).sum())
    st["extent"] = float(np.linalg.norm(np.percentile(h, 95, axis=0) - np.percentile(h, 5, axis=0)))
    idx = np.where(ok)[0]
    step = np.linalg.norm(np.diff(h, axis=0), axis=1)
    consec = np.diff(idx) == 1                                   # seulement entre trames voisines
    jumps = [(int(idx[i + 1]), float(step[i])) for i in np.where(consec & (step > JUMP_M))[0]]
    st["jumps"] = jumps
    st["step_max"] = float(step[consec].max()) if consec.any() else 0.0
    d = float(S["plane"][3]) if np.all(np.isfinite(S["plane"])) else None
    if d is not None:
        nose = d + J[ok][:, 0] @ S["up"]
        st["height"] = float(np.nanpercentile(nose, 90)) + 0.12
    rel = J[ok][:, ARMS_LEGS] - h[:, None, :]
    st["pose_std"] = float(np.nanmean(np.nanstd(rel, axis=0)))
    st["conf"] = float(C[ok].mean())
    st["m_up"] = float(M[ok][:, [11, 12, 23, 24]].mean())
    st["m_leg"] = float(M[ok][:, [25, 26, 27, 28]].mean())
    return st


def diagnose(S):
    P = S["J"].shape[1]
    stats = [person_stats(S, p) for p in range(P)]
    active = [s.get("extent", 0) > STATIC_EXTENT_M or s.get("pose_std", 0) > STATIC_POSE_M for s in stats]
    verdicts = []
    for p, s in enumerate(stats):
        why = []
        if s["n"] < 2:
            verdicts.append(["trop peu de trames"])
            continue
        others_active = any(a for q, a in enumerate(active) if q != p)
        if s["extent"] < STATIC_EXTENT_M and s["pose_std"] < STATIC_POSE_M and others_active:
            why.append(f"immobile (étendue {s['extent']:.2f} m, membres ±{100 * s['pose_std']:.1f} cm) alors qu'une autre personne bouge")
        if "height" in s and not (H_MIN <= s["height"] <= H_MAX):
            why.append(f"taille {s['height']:.2f} m hors de {H_MIN}-{H_MAX} m")
        if s["conf"] < 0.5:
            why.append(f"confiance moyenne basse ({s['conf']:.2f})")
        if s["frac"] < 0.3:
            why.append(f"présente seulement {100 * s['frac']:.0f} % du temps")
        verdicts.append(why)
    pairs = []
    for p in range(P):
        for q in range(p + 1, P):
            both = S["pres"][:, p] & S["pres"][:, q]
            if both.sum() < 2:
                continue
            hp, hq = hip_of(S["J"][:, p]), hip_of(S["J"][:, q])
            dist = np.linalg.norm(hp - hq, axis=1)
            jd = np.nanmean(np.linalg.norm(S["J"][:, p] - S["J"][:, q], axis=2), axis=1)
            dup = both & (dist < DUP_HIP_M) & (jd < DUP_JOINT_M)
            pairs.append((p, q, int(both.sum()), float(np.nanmin(dist[both])), float(np.nanmax(dist[both])), int(dup.sum())))
    return stats, verdicts, pairs


def main():
    ap = argparse.ArgumentParser(description="Diagnostic des identités d'un squelette brut multi-personnes")
    ap.add_argument("npz")
    a = ap.parse_args()
    try:
        S = load(a.npz)
    except Exception as exc:
        print(f"Erreur : {exc}")
        return 2
    stats, verdicts, pairs = diagnose(S)
    T, P = S["J"].shape[:2]
    print("=" * 74)
    print(f"{os.path.basename(a.npz)} : {T} trames, {T / S['fps']:.1f} s, {P} identité(s)")
    bad = 0
    for p, (s, why) in enumerate(zip(stats, verdicts)):
        print("-" * 74)
        print(f"IDENTITÉ {int(S['pid'][p])}")
        if s["n"] < 2:
            print("  [ATTENTION] présence   moins de 2 trames")
            bad += 1
            continue
        print(f"  présente {100 * s['frac']:.0f} % ({s['dur']:.1f} s) | bassin x={s['x']:+.2f} m, z={s['z']:.2f} m | trajet {s['path']:.2f} m, étendue {s['extent']:.2f} m")
        print(f"  saut maximal du bassin entre 2 trames : {s['step_max']:.2f} m"
              + (f" | {len(s['jumps'])} saut(s) > {JUMP_M} m aux trames " + ", ".join(str(f) for f, _ in s['jumps'][:8]) + " : permutation probable" if s["jumps"] else ""))
        if "height" in s:
            print(f"  taille estimée {s['height']:.2f} m | activité des membres ±{100 * s['pose_std']:.1f} cm | confiance {s['conf']:.2f}")
        print(f"  profondeur mesurée : haut du corps {100 * s['m_up']:.0f} %, jambes {100 * s['m_leg']:.0f} %")
        if s["jumps"]:
            bad += 1
        if why:
            bad += 1
            print("  [FANTÔME PROBABLE] " + " ; ".join(why))
        else:
            print("  [OK]")
    if pairs:
        print("-" * 74)
        print("PAIRES")
        for p, q, nb, dmin, dmax, dup in pairs:
            tag = "[DOUBLON PROBABLE]" if dup >= 3 else "[OK]"
            if dup >= 3:
                bad += 1
            print(f"  {int(S['pid'][p])}-{int(S['pid'][q])} : bassins à {dmin:.2f}-{dmax:.2f} m sur {nb} trames communes ; trames doublon : {dup}  {tag}")
    print("=" * 74)
    print("DIAGNOSTIC : " + ("aucune identité suspecte" if bad == 0 else f"{bad} point(s) à examiner (voir ci-dessus)"))
    print("=" * 74)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
