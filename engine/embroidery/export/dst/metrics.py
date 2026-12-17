"""Metricas de desvio geometrico do roundtrip DST."""
from __future__ import annotations

import math


def desvio_roundtrip(origem_norm, decoded_points_mm) -> dict:
    """Compara os alvos originais (mm) com os pontos decodificados do DST.

    Splits de movimento inserem waypoints JUMP intermediarios ao longo da reta ate o
    alvo. Por isso alinhamos por avanco: para cada alvo original procuramos, a partir
    da posicao corrente, o primeiro ponto decodificado dentro da tolerancia. TRIM nao
    entra (spec 39).
    """
    orig = [(c.x_mm, c.y_mm) for c in origem_norm if c.kind in ("STITCH", "JUMP")]
    dec = [(x, y) for x, y, k in decoded_points_mm if k in ("STITCH", "JUMP")]
    if not orig or not dec:
        return {"max_mm": 0.0, "mean_mm": 0.0, "compared": 0, "unmatched": len(orig),
                "count_match": len(orig) == len(dec), "extra_waypoints": 0}

    difs: list[float] = []
    j = 0
    unmatched = 0
    for ox, oy in orig:
        melhor = None
        # janela de busca curta: no maximo alguns waypoints de split a frente
        for k in range(j, min(len(dec), j + 12)):
            d = math.hypot(dec[k][0] - ox, dec[k][1] - oy)
            if melhor is None or d < melhor[0]:
                melhor = (d, k)
            if d <= 0.2:
                break
        if melhor is None:
            unmatched += 1
            continue
        difs.append(melhor[0])
        j = melhor[1] + 1
        if melhor[0] > 0.3:
            unmatched += 1

    return {
        "max_mm": max(difs) if difs else 0.0,
        "mean_mm": (sum(difs) / len(difs)) if difs else 0.0,
        "compared": len(difs),
        "unmatched": unmatched,
        "count_match": len(orig) == len(dec),
        "extra_waypoints": len(dec) - len(orig),
    }
