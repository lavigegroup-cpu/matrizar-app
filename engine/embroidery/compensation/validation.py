"""Validacao da geometria compensada."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon


def validar_compensacao(res, settings) -> list[str]:
    w = list(res.warnings)
    g = res.compensated_geometry
    if g is None or g.is_empty or g.area <= 0:
        return sorted(set(w + ["COMPENSATION_GEOMETRY_INVALID"]))
    if not g.is_valid:
        w.append("COMPENSATION_GEOMETRY_INVALID")
    if abs(res.compensation_mm) > settings.max_pull_compensation_mm + 1e-6:
        w.append("COMPENSATION_TOO_LARGE")
    return sorted(set(w))
