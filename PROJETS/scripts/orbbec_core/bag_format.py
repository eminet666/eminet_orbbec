# -*- coding: utf-8 -*-
"""bag_format.py - Format ROS bag v2.0 (Orbbec) : constantes, enregistrements, décodage des messages de métadonnées."""
from __future__ import annotations

import bz2
import re
import struct
from typing import Iterator

import numpy as np

try:  # lz4 est requis pour les .bag compressés (le cas par défaut d'Orbbec Viewer)
    import lz4.frame as _lz4
except ImportError:  # pragma: no cover
    _lz4 = None

OP_MSG_DATA, OP_BAG_HEADER, OP_INDEX_DATA = 0x02, 0x03, 0x04
OP_CHUNK, OP_CHUNK_INFO, OP_CONNECTION = 0x05, 0x06, 0x07

KIND_BY_TYPE = {1: "ir", 2: "color", 3: "depth"}
INVALID_DEPTH_ABOVE = 60000          # 65535 = valeur « invalide » du capteur
_RE_FRAME = re.compile(r"frameType_(\d+)")
_RE_PROFILE = re.compile(r"streamProfileType_(\d+)")


# ----------------------------------------------------------------------------
# Outils bas niveau
# ----------------------------------------------------------------------------
def _fields(buf: bytes) -> dict[bytes, bytes]:
    out: dict[bytes, bytes] = {}
    pos, n = 0, len(buf)
    while pos + 4 <= n:
        ln = struct.unpack_from("<I", buf, pos)[0]
        pos += 4
        if pos + ln > n:
            break
        item = buf[pos:pos + ln]
        pos += ln
        eq = item.find(b"=")
        if eq > 0:
            out[item[:eq]] = item[eq + 1:]
    return out


def _decompress(comp: str, data: bytes) -> bytes:
    if comp == "lz4":
        if _lz4 is None:
            raise RuntimeError("Le module 'lz4' est requis pour lire ce .bag :  pip install lz4")
        return _lz4.decompress(data)
    if comp == "bz2":
        return bz2.decompress(data)
    return data


def _iter_records(raw: bytes) -> Iterator[tuple[dict[bytes, bytes], bytes]]:
    pos, n = 0, len(raw)
    while pos + 8 <= n:
        hl = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        hdr = _fields(raw[pos:pos + hl])
        pos += hl
        dl = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        yield hdr, raw[pos:pos + dl]
        pos += dl


def _rd_str(buf: bytes, pos: int) -> tuple[str, int]:
    ln = struct.unpack_from("<I", buf, pos)[0]
    pos += 4
    return buf[pos:pos + ln].decode("utf-8", "replace"), pos + ln


def _parse_image(payload: bytes) -> tuple[int, int, str, bytes]:
    """sensor_msgs/Image -> (height, width, encoding, data)."""
    pos = 12                               # seq + stamp
    _, pos = _rd_str(payload, pos)         # frame_id
    h, w = struct.unpack_from("<II", payload, pos)
    pos += 8
    enc, pos = _rd_str(payload, pos)
    pos += 1 + 4                           # is_bigendian + step
    dl = struct.unpack_from("<I", payload, pos)[0]
    pos += 4
    return h, w, enc.lower(), payload[pos:pos + dl]


def _parse_profile(payload: bytes) -> dict:
    pos = 12
    _, pos = _rd_str(payload, pos)
    stype, fmt = payload[pos], payload[pos + 1]
    pos += 2
    rot = np.frombuffer(payload, "<f4", 9, pos).reshape(3, 3).copy()
    pos += 36
    trans = np.frombuffer(payload, "<f4", 3, pos).copy()
    pos += 12
    w, h, fps = struct.unpack_from("<HHH", payload, pos)
    pos += 6
    k = np.frombuffer(payload, "<f4", 4, pos)
    pos += 16
    dist = np.frombuffer(payload, "<f4", 8, pos).copy()
    return dict(stream_type=stype, fmt=fmt, width=w, height=h, fps=float(fps),
                fx=float(k[0]), fy=float(k[1]), cx=float(k[2]), cy=float(k[3]),
                dist=dist, rotation=rot, translation_mm=trans)


def _parse_device_info(payload: bytes) -> dict:
    pos = 12
    _, pos = _rd_str(payload, pos)
    name, pos = _rd_str(payload, pos)
    _, pos = _rd_str(payload, pos)       # fullName
    _, pos = _rd_str(payload, pos)       # asicName
    pos += 4                             # vid, pid
    _, pos = _rd_str(payload, pos)       # uid
    sn, pos = _rd_str(payload, pos)
    fw, pos = _rd_str(payload, pos)
    return dict(name=name, serial=sn, firmware=fw)
