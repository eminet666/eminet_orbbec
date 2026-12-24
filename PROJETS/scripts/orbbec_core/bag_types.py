# -*- coding: utf-8 -*-
"""bag_types.py - Structures de données rendues par BagReader."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


# ----------------------------------------------------------------------------
# Structures de données
# ----------------------------------------------------------------------------
@dataclass
class StreamInfo:
    kind: str                    # "color" | "depth" | "ir"
    stream_type: int
    width: int
    height: int
    fps: float
    count: int                   # nombre de trames dans le fichier
    encoding: str = ""           # ex. mjpg, mono16
    fx: float = 0.0
    fy: float = 0.0
    cx: float = 0.0
    cy: float = 0.0
    dist: np.ndarray = field(default_factory=lambda: np.zeros(8, np.float32))  # k1..k6,p1,p2
    rotation: np.ndarray = field(default_factory=lambda: np.zeros((3, 3), np.float32))
    translation_mm: np.ndarray = field(default_factory=lambda: np.zeros(3, np.float32))


@dataclass
class BagInfo:
    path: str
    size_mb: float
    compression: str
    duration: float
    streams: dict[str, StreamInfo]
    device_name: str = ""
    serial: str = ""
    firmware: str = ""
    indexed: bool = True
    has_calibration: bool = True
    topics: dict[str, int] = field(default_factory=dict)

    def summary(self) -> str:
        parts = [Path(self.path).name, f"{self.size_mb:.1f} Mo", f"{self.duration:.2f} s"]
        for k, label in (("color", "Color"), ("depth", "Depth"), ("ir", "IR")):
            s = self.streams.get(k)
            if s:
                parts.append(f"{label} {s.width}x{s.height}@{s.fps:.0f} ({s.count} tr.)")
        parts.append(f"LZ4" if self.compression == "lz4" else self.compression)
        return "  |  ".join(parts)


@dataclass
class Frame:
    index: int                           # numéro de la trame dans la plage demandée (0 = première)
    t: float                             # secondes depuis la 1re trame de référence
    depth_mm: np.ndarray | None = None   # uint16 (H, W), 0 = invalide
    color_bgr: np.ndarray | None = None  # uint8 (H, W, 3)
    ir: np.ndarray | None = None         # uint16 (H, W)
    t_color: float | None = None
    color_dt_ms: float | None = None     # écart de timestamp couleur - profondeur (ms)


@dataclass
class _Msg:
    t_ns: int
    payload: bytes
