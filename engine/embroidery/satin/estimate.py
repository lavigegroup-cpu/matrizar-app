"""Estimativa previa do custo do satin + guarda contra explosao."""
from __future__ import annotations

from .geometry import comprimentos_acumulados


def pre_estimar(centerline: list[list[float]], settings) -> tuple[int, list[str]]:
    if len(centerline) < 2:
        return 0, ["SATIN_CENTERLINE_INVALID"]
    L = comprimentos_acumulados(centerline)[-1]
    if L <= 0:
        return 0, ["SATIN_CENTERLINE_INVALID"]
    pares = int(L / max(settings.min_spacing_mm, 1e-6)) + 2
    # 2 pontos por par + margem para splits
    est = int(pares * 2 * (1.6 if settings.split_enabled else 1.0))
    w: list[str] = []
    if est > settings.max_stitches_per_object:
        w.append("SATIN_STITCH_LIMIT_EXCEEDED")
    return est, w
