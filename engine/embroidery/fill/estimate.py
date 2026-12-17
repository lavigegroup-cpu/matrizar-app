"""Estimativa previa de custo do fill + guarda contra explosao de pontos."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon

from .scanlines import estimar_pontos


def pre_estimar(poly: Polygon | MultiPolygon, settings) -> tuple[int, list[str]]:
    """Retorna (estimativa_de_stitches, warnings). Nao roda o fill de verdade."""
    area = poly.area
    warnings: list[str] = []

    if area < settings.min_region_mm2:
        warnings.append("FILL_REGION_TOO_SMALL")

    minx, miny, maxx, maxy = poly.bounds
    menor_lado = min(maxx - minx, maxy - miny)
    if menor_lado < settings.min_width_mm:
        warnings.append("FILL_TOO_NARROW")

    est = estimar_pontos(area, settings.row_spacing_mm, settings.target_stitch_length_mm)
    if est > settings.max_stitches_per_object:
        warnings.append("FILL_STITCH_LIMIT_EXCEEDED")

    return est, warnings
