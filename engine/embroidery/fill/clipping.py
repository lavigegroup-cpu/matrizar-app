"""Interseccao de cada scanline com o polygon - holes -> segmentos internos."""
from __future__ import annotations

from shapely.geometry import (
    GeometryCollection,
    LineString,
    MultiLineString,
    MultiPolygon,
    Polygon,
)


def segmentos_da_linha(
    poly: Polygon | MultiPolygon,
    y: float,
    minx: float,
    maxx: float,
    min_seg_mm: float,
) -> list[tuple[float, float]]:
    """Retorna [(x0, x1), ...] ordenados: as partes da scanline que ficam DENTRO do poly.

    Buracos ficam automaticamente de fora (poly tem interiors). Segmentos menores
    que `min_seg_mm` sao descartados.
    """
    linha = LineString([(minx - 1.0, y), (maxx + 1.0, y)])
    inter = poly.intersection(linha)
    partes: list[LineString] = []
    if inter.is_empty:
        return []
    if isinstance(inter, LineString):
        partes = [inter]
    elif isinstance(inter, (MultiLineString, GeometryCollection)):
        for g in inter.geoms:
            if isinstance(g, LineString) and not g.is_empty:
                partes.append(g)

    segs: list[tuple[float, float]] = []
    for g in partes:
        xs = [c[0] for c in g.coords]
        x0, x1 = min(xs), max(xs)
        if x1 - x0 >= min_seg_mm:
            segs.append((x0, x1))
    segs.sort()
    return segs
