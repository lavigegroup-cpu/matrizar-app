"""Geometria de apoio ao fill: rotacao para o frame de preenchimento e testes."""
from __future__ import annotations

import math

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon


def centro(geom) -> tuple[float, float]:
    minx, miny, maxx, maxy = geom.bounds
    return ((minx + maxx) / 2.0, (miny + maxy) / 2.0)


def rotacionar_geom(geom, angle_deg: float, origem: tuple[float, float]):
    """Rotaciona uma geometria shapely em torno de `origem` (nao muta a original)."""
    return affinity.rotate(geom, angle_deg, origin=origem, use_radians=False)


def rotacionar_ponto(x: float, y: float, angle_deg: float, ox: float, oy: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    dx, dy = x - ox, y - oy
    return (ox + dx * ca - dy * sa, oy + dx * sa + dy * ca)


def rotacionar_pontos(pts, angle_deg: float, origem: tuple[float, float]):
    ox, oy = origem
    return [list(rotacionar_ponto(x, y, angle_deg, ox, oy)) for x, y in pts]


def segmento_dentro(
    a: tuple[float, float],
    b: tuple[float, float],
    poly: Polygon | MultiPolygon,
    epsilon_mm: float,
) -> bool:
    """True se o segmento a-b permanece dentro do poly (holes contam como fora)."""
    seg = LineString([a, b])
    if seg.length < 1e-9:
        return True
    fora = seg.difference(poly.buffer(epsilon_mm))
    return fora.length <= max(epsilon_mm, seg.length * 0.02)


def ponto_dentro(x: float, y: float, poly: Polygon | MultiPolygon, epsilon_mm: float) -> bool:
    from shapely.geometry import Point

    return poly.buffer(epsilon_mm).contains(Point(x, y))


def principal_axis_angle(geom: Polygon | MultiPolygon) -> float:
    """Angulo (graus, 0..180) do eixo dominante da forma, via PCA dos vertices."""
    if geom.geom_type == "Polygon":
        coords = list(geom.exterior.coords)
    else:
        coords = []
        for p in geom.geoms:
            coords.extend(p.exterior.coords)
    if len(coords) < 3:
        return 0.0
    n = len(coords)
    mx = sum(c[0] for c in coords) / n
    my = sum(c[1] for c in coords) / n
    sxx = sum((c[0] - mx) ** 2 for c in coords) / n
    syy = sum((c[1] - my) ** 2 for c in coords) / n
    sxy = sum((c[0] - mx) * (c[1] - my) for c in coords) / n
    # angulo do autovetor principal da matriz de covariancia 2x2
    ang = 0.5 * math.atan2(2.0 * sxy, sxx - syy)
    deg = math.degrees(ang) % 180.0
    return round(deg, 3)


def componentes(geom: Polygon | MultiPolygon) -> list[Polygon]:
    if geom.geom_type == "Polygon":
        return [geom]
    return [g for g in geom.geoms if g.area > 0]
