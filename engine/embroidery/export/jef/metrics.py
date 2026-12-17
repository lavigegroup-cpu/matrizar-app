"""Metricas de cor JEF: mapeamento RGB -> indice de paleta Janome + distancia."""
from __future__ import annotations

import math

from ..common.palette_map import hex_para_rgb, nearest_jef_thread_color


def analisar_cores_jef(palette_hex: list[str], readback_threads: list[tuple[int, int, int]]) -> dict:
    origem = [hex_para_rgb(h) for h in palette_hex]
    mapeadas = [nearest_jef_thread_color(rgb) for rgb in origem]
    max_dist = max((m["color_distance"] for m in mapeadas), default=0.0)
    rb_dists = []
    for i, m in enumerate(mapeadas):
        if i < len(readback_threads):
            rb = readback_threads[i]
            rb_dists.append(math.sqrt(sum((a - b) ** 2 for a, b in zip(m["mapped_rgb"], rb))))
    return {
        "mapped_jef": mapeadas,                 # original_rgb, index, mapped_rgb, color_distance
        "readback_rgb": [list(c) for c in readback_threads],
        "max_color_distance": round(max_dist, 2),
        "readback_index_match": all(d < 1.0 for d in rb_dists) if rb_dists else True,
    }
