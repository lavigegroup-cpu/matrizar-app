"""Zigzag underlay para satin: mais aberto e menos largo que o top satin."""
from __future__ import annotations

import math

from .running_underlay import comprimento, reamostrar


def _normal(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    return (-dy / n, dx / n)


def build(
    centerline_mm: list[list[float]],
    satin_width_mm: float,
    settings,
) -> tuple[list[list[float]], list[str]]:
    if not centerline_mm or len(centerline_mm) < 2 or satin_width_mm <= 0:
        return [], ["UNDERLAY_INVALID"]

    largura = max(0.6, satin_width_mm * settings.zigzag_width_factor)
    eixo = reamostrar(centerline_mm, max(settings.zigzag_spacing_mm, 0.8))
    if len(eixo) < 2:
        return [], ["UNDERLAY_INVALID"]

    pts: list[list[float]] = []
    lado = 1
    for i, c in enumerate(eixo):
        a = eixo[max(0, i - 1)]
        b = eixo[min(len(eixo) - 1, i + 1)]
        nx, ny = _normal(a, b)
        pts.append([c[0] + nx * lado * largura / 2, c[1] + ny * lado * largura / 2])
        lado = -lado
    return pts, []
