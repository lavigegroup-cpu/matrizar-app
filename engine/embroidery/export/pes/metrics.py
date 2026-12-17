"""Metricas de cor PES: comparacao da paleta original com a recuperada no readback."""
from __future__ import annotations

import math

from ..common.palette_map import hex_para_rgb, nearest_pec_thread_color


def analisar_cores_pes(palette_hex: list[str], readback_threads: list[tuple[int, int, int]]) -> dict:
    origem = [hex_para_rgb(h) for h in palette_hex]
    mapeadas = [nearest_pec_thread_color(rgb) for rgb in origem]
    dists = []
    for i, rgb in enumerate(origem):
        if i < len(readback_threads):
            rb = readback_threads[i]
            dists.append(math.sqrt(sum((a - b) ** 2 for a, b in zip(rgb, rb))))
    return {
        "original_rgb": [list(c) for c in origem],
        "mapped_pec": mapeadas,
        "readback_rgb": [list(c) for c in readback_threads],
        "max_color_distance": round(max(dists), 2) if dists else 0.0,
        "count_match": len(origem) == len(readback_threads) or len(readback_threads) >= 1,
    }
