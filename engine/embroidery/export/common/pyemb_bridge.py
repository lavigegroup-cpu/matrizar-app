"""Ponte isolada com pyembroidery: FormatStream + paleta -> bytes; bytes -> readback.

Nada fora deste modulo (e do encoder DST) fala com pyembroidery diretamente.
"""
from __future__ import annotations

import io
import math

import pyembroidery

from .palette_map import hex_para_rgb

_CMD = {"STITCH": pyembroidery.STITCH, "JUMP": pyembroidery.JUMP}


def construir_emb_pattern(stream_items, palette_hex: list[str]):
    p = pyembroidery.EmbPattern()
    cores = [hex_para_rgb(h) for h in palette_hex] or [(32, 32, 32)]
    n_cc = sum(1 for k, *_ in stream_items if k == "COLOR_CHANGE")
    # threadlist precisa cobrir todos os blocos de cor (inicial + 1 por COLOR_CHANGE)
    n_threads = max(len(cores), n_cc + 1) + 1
    for i in range(n_threads):
        p.add_thread({"rgb": cores[i % len(cores)]})

    for kind, xu, yu in stream_items:
        if kind in _CMD:
            p.add_stitch_absolute(_CMD[kind], float(xu), float(yu))
        elif kind == "COLOR_CHANGE":
            p.add_command(pyembroidery.COLOR_CHANGE)
        elif kind == "STOP":
            p.add_command(pyembroidery.STOP)
        elif kind == "END":
            p.add_command(pyembroidery.END)
    if not stream_items or stream_items[-1][0] != "END":
        p.add_command(pyembroidery.END)
    return p


# data fixa -> writers que carimbam data (JEF) ficam byte-deterministicos
_FIXED_SETTINGS = {"date": "19800101000000"}


def escrever(writer, stream_items, palette_hex: list[str]) -> bytes:
    p = construir_emb_pattern(stream_items, palette_hex)
    buf = io.BytesIO()
    try:
        writer(p, buf, dict(_FIXED_SETTINGS))
    except TypeError:
        buf = io.BytesIO()
        writer(p, buf)
    return buf.getvalue()


def ler(reader, raw: bytes) -> dict:
    """readback via pyembroidery -> comandos normalizados + paleta + bounds."""
    q = reader(io.BytesIO(raw))
    pts: list[tuple[float, float, str]] = []
    for x, y, cmd in q.stitches:
        base = cmd & pyembroidery.COMMAND_MASK
        if base == pyembroidery.STITCH:
            kind = "STITCH"
        elif base == pyembroidery.JUMP:
            kind = "JUMP"
        elif base == pyembroidery.COLOR_CHANGE:
            kind = "COLOR_CHANGE"
        elif base == pyembroidery.STOP:
            kind = "STOP"
        elif base == pyembroidery.END:
            kind = "END"
        elif base == pyembroidery.TRIM:
            kind = "TRIM"
        else:
            kind = "OTHER"
        pts.append((float(x), float(y), kind))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    bounds = [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)] if xs else [0, 0, 0, 0]
    threads = [(t.get_red(), t.get_green(), t.get_blue()) for t in q.threadlist]
    return {
        "points_units": pts,
        "bounds_units": bounds,
        "threads_rgb": threads,
        "stitch_count": sum(1 for _, _, k in pts if k == "STITCH"),
        "jump_count": sum(1 for _, _, k in pts if k == "JUMP"),
        "color_change_count": sum(1 for _, _, k in pts if k == "COLOR_CHANGE"),
        "final_point_units": [pts[-1][0], pts[-1][1]] if pts else None,
    }


def deviation(stream, readback, unit_mm: float) -> dict:
    """Compara alvos originais (units) x pontos decodificados (units) por avanco."""
    orig = [(x, y) for k, x, y in stream.items if k in ("STITCH", "JUMP")]
    dec = [(x, y) for x, y, k in readback["points_units"] if k in ("STITCH", "JUMP")]
    if not orig or not dec:
        return {"max_mm": 0.0, "mean_mm": 0.0, "compared": 0, "unmatched": len(orig),
                "count_match": len(orig) == len(dec)}
    difs: list[float] = []
    j = 0
    unmatched = 0
    for ox, oy in orig:
        melhor = None
        for k in range(j, min(len(dec), j + 12)):
            d = math.hypot(dec[k][0] - ox, dec[k][1] - oy) * unit_mm
            if melhor is None or d < melhor[0]:
                melhor = (d, k)
            if d <= 0.2:
                break
        if melhor is None:
            unmatched += 1
            continue
        difs.append(melhor[0])
        j = melhor[1] + 1
        if melhor[0] > 0.35:
            unmatched += 1
    return {
        "max_mm": max(difs) if difs else 0.0,
        "mean_mm": (sum(difs) / len(difs)) if difs else 0.0,
        "compared": len(difs),
        "unmatched": unmatched,
        "count_match": len(orig) == len(dec),
        "extra_waypoints": len(dec) - len(orig),
    }
