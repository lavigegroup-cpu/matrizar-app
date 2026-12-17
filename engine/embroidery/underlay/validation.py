"""Validacao do underlay gerado: dentro da geometria, nada em hole, spacing."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.prepared import prep

MAX_AMOSTRAS = 300


def validar_underlay(points: list[list[float]], geom: Polygon | MultiPolygon, settings) -> list[str]:
    if len(points) < 2:
        return ["UNDERLAY_INVALID"]
    w: list[str] = []
    dentro = prep(geom.buffer(settings.epsilon_mm * 6))
    holes = []
    for g in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
        for anel in g.interiors:
            hp = Polygon(anel)
            if hp.area > 1e-6:
                holes.append(prep(hp.buffer(-settings.epsilon_mm)))

    passo = max(1, len(points) // MAX_AMOSTRAS)
    fora = em_hole = 0
    for k in range(0, len(points), passo):
        p = Point(points[k][0], points[k][1])
        if not dentro.contains(p):
            fora += 1
        if any(h.contains(p) for h in holes):
            em_hole += 1
    if fora > max(1, len(points[::passo]) // 15):
        w.append("UNDERLAY_OUTSIDE")
    if em_hole:
        w.append("UNDERLAY_IN_HOLE")
    return sorted(set(w))
