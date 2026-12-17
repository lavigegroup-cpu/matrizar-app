"""Validacao do satin gerado."""
from __future__ import annotations

import math

from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.prepared import prep

MAX_AMOSTRAS = 400


def _pct(vals, p):
    if not vals:
        return 0.0
    xs = sorted(vals)
    i = min(len(xs) - 1, max(0, int(round(p / 100.0 * (len(xs) - 1)))))
    return xs[i]


def estatisticas(points, closed=False) -> dict:
    if len(points) < 2:
        return {"min": 0.0, "max": 0.0, "avg": 0.0, "p95": 0.0}
    segs = [points[i].distance_to(points[i + 1]) for i in range(len(points) - 1)]
    return {
        "min": min(segs),
        "max": max(segs),
        "avg": sum(segs) / len(segs),
        "p95": _pct(segs, 95),
    }


def validar_satin(points, poly: Polygon | MultiPolygon, settings, rail_crossings: int) -> list[str]:
    w: list[str] = []
    if len(points) < 2:
        return ["SATIN_CENTERLINE_INVALID"]

    if rail_crossings > 0:
        w.append("SATIN_RAIL_CROSSING")

    holes = []
    for g in (poly.geoms if poly.geom_type == "MultiPolygon" else [poly]):
        for anel in g.interiors:
            hp = Polygon(anel)
            if hp.area > 1e-6:
                holes.append(prep(hp.buffer(-settings.epsilon_mm)))

    dentro = prep(poly.buffer(settings.epsilon_mm * 4))
    passo = max(1, len(points) // MAX_AMOSTRAS)
    fora = 0
    seg_fora = 0
    for i in range(0, len(points), passo):
        p = Point(points[i].x_mm, points[i].y_mm)
        if not dentro.contains(p):
            fora += 1
        if any(h.contains(p) for h in holes):
            w.append("SATIN_HOLE_AMBIGUOUS")

    # o SEGMENTO (nao so os extremos) precisa ficar majoritariamente dentro
    for i in range(0, len(points) - 1, max(1, passo)):
        a = (points[i].x_mm, points[i].y_mm)
        b = (points[i + 1].x_mm, points[i + 1].y_mm)
        seg = LineString([a, b])
        if seg.length < 1e-6:
            continue
        if seg.intersection(poly.buffer(settings.epsilon_mm)).length < seg.length * 0.7:
            seg_fora += 1
    if fora:
        w.append("SATIN_STITCH_OUTSIDE")
    if seg_fora > max(1, len(points) // 40):
        w.append("SATIN_STITCH_OUTSIDE")

    st = estatisticas(points)
    if st["max"] > settings.max_stitch_length_mm * 1.05:
        w.append("SATIN_STITCH_TOO_LONG")
    if st["min"] < settings.min_stitch_length_mm * 0.5:
        w.append("SATIN_INNER_MICROSTITCH")
    if len(points) > settings.max_stitches_per_object:
        w.append("SATIN_EXCESSIVE_STITCH_COUNT")
    return sorted(set(w))
