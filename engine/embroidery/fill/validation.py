"""Validacao do fill gerado: pontos dentro, nada em hole, spacing, limites."""
from __future__ import annotations

import math

from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.prepared import prep

MAX_AMOSTRAS = 600
JUMPS_EXCESSIVOS = 120
DENSO_DEMAIS_MM = 0.2
ESPARSO_DEMAIS_MM = 2.5


def _pct(vals, p):
    if not vals:
        return 0.0
    xs = sorted(vals)
    i = min(len(xs) - 1, max(0, int(round(p / 100.0 * (len(xs) - 1)))))
    return xs[i]


def estatisticas_stitch(points, jumps_idx: set[int]) -> dict:
    segs = []
    for i in range(len(points) - 1):
        if i in jumps_idx:
            continue
        segs.append(points[i].distance_to(points[i + 1]))
    if not segs:
        return {"min": 0.0, "max": 0.0, "avg": 0.0, "p95": 0.0}
    return {
        "min": min(segs),
        "max": max(segs),
        "avg": sum(segs) / len(segs),
        "p95": _pct(segs, 95),
    }


def validar_fill(points, jump_count: int, poly: Polygon | MultiPolygon, settings) -> list[str]:
    w: list[str] = []
    if not points:
        return ["FILL_ROW_INVALID"]

    holes = []
    for g in (poly.geoms if poly.geom_type == "MultiPolygon" else [poly]):
        for anel in g.interiors:
            holes.append(Polygon(anel))

    dentro = prep(poly.buffer(settings.epsilon_mm * 3))
    holes_prep = [prep(h.buffer(-settings.epsilon_mm)) for h in holes if h.area > 1e-6]

    passo = max(1, len(points) // MAX_AMOSTRAS)
    fora = 0
    em_hole = 0
    for i in range(0, len(points), passo):
        p = Point(points[i].x_mm, points[i].y_mm)
        if not dentro.contains(p):
            fora += 1
        if any(hp.contains(p) for hp in holes_prep):
            em_hole += 1
    if fora:
        w.append("FILL_STITCH_OUTSIDE")
    if em_hole:
        w.append("FILL_STITCH_IN_HOLE")

    if jump_count > JUMPS_EXCESSIVOS:
        w.append("FILL_EXCESSIVE_JUMPS")
    if len(points) > settings.max_stitches_per_object:
        w.append("FILL_EXCESSIVE_STITCH_COUNT")

    rs = settings.row_spacing_mm
    if rs < DENSO_DEMAIS_MM:
        w.append("FILL_TOO_DENSE")
    if rs > ESPARSO_DEMAIS_MM:
        w.append("FILL_TOO_SPARSE")
    return sorted(set(w))
