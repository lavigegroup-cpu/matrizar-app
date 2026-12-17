"""Geometria de apoio ao satin: tangente/normal, raios e testes de contencao."""
from __future__ import annotations

import math

from shapely.geometry import LineString, MultiPolygon, Point, Polygon


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def comprimentos_acumulados(pts: list[list[float]]) -> list[float]:
    acc = [0.0]
    for i in range(1, len(pts)):
        acc.append(acc[-1] + _dist(pts[i - 1], pts[i]))
    return acc


def interpolar(pts: list[list[float]], acc: list[float], s: float) -> list[float]:
    L = acc[-1]
    if s <= 0:
        return list(pts[0])
    if s >= L:
        return list(pts[-1])
    lo, hi = 0, len(acc) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if acc[mid] <= s:
            lo = mid + 1
        else:
            hi = mid
    j = lo
    seg = acc[j] - acc[j - 1]
    t = 0.0 if seg < 1e-12 else (s - acc[j - 1]) / seg
    a, b = pts[j - 1], pts[j]
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def tangente_no_arco(pts: list[list[float]], acc: list[float], s: float, delta: float = 0.4) -> tuple[float, float]:
    """Tangente unitaria na centerline no comprimento de arco `s`."""
    L = acc[-1]
    a = interpolar(pts, acc, max(0.0, s - delta))
    b = interpolar(pts, acc, min(L, s + delta))
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1e-9:
        return (1.0, 0.0)
    return (dx / n, dy / n)


def normal_de(tangente: tuple[float, float]) -> tuple[float, float]:
    tx, ty = tangente
    return (-ty, tx)  # gira 90 graus (esquerda)


def raio_ate_borda(
    centro: tuple[float, float],
    direcao: tuple[float, float],
    poly: Polygon | MultiPolygon,
    max_len: float,
) -> tuple[float, tuple[float, float] | None, bool]:
    """Lanca um raio de `centro` na `direcao`. Retorna (dist, ponto_na_borda, tocou_hole).

    Usa a interseccao com o boundary do poly. `tocou_hole` = o hit mais proximo esta
    num anel interno (buraco).
    """
    fim = (centro[0] + direcao[0] * max_len, centro[1] + direcao[1] * max_len)
    raio = LineString([centro, fim])

    melhor_d = None
    melhor_p = None
    tocou_hole = False

    geoms = poly.geoms if poly.geom_type == "MultiPolygon" else [poly]
    for g in geoms:
        aneis = [("ext", g.exterior)] + [("hole", r) for r in g.interiors]
        for tipo, anel in aneis:
            inter = raio.intersection(anel)
            if inter.is_empty:
                continue
            candidatos: list[tuple[float, float]] = []
            geoms_i = inter.geoms if inter.geom_type.startswith("Multi") or inter.geom_type == "GeometryCollection" else [inter]
            for gi in geoms_i:
                if gi.is_empty:
                    continue
                if gi.geom_type == "Point":
                    candidatos.append((gi.x, gi.y))
                elif gi.geom_type == "LineString":
                    # raio colinear com a borda: usa os extremos do trecho
                    for cx, cy in gi.coords:
                        candidatos.append((cx, cy))
            for cx, cy in candidatos:
                d = _dist(centro, (cx, cy))
                if d < 1e-6:
                    continue
                pt = type("P", (), {"x": cx, "y": cy})()
                if melhor_d is None or d < melhor_d:
                    melhor_d = d
                    melhor_p = (pt.x, pt.y)
                    tocou_hole = tipo == "hole"
    if melhor_p is None:
        return (max_len, None, False)
    return (melhor_d, melhor_p, tocou_hole)


def segmento_dentro(a, b, poly: Polygon | MultiPolygon, epsilon_mm: float, frac_min: float = 0.85) -> bool:
    """True se a maior parte do segmento a-b fica dentro do poly (nao so os extremos)."""
    seg = LineString([a, b])
    if seg.length < 1e-9:
        return True
    dentro = seg.intersection(poly.buffer(epsilon_mm))
    return dentro.length >= seg.length * frac_min


def ponto_dentro(x, y, poly: Polygon | MultiPolygon, epsilon_mm: float) -> bool:
    return poly.buffer(epsilon_mm).contains(Point(x, y))


def segmentos_cruzam(a1, a2, b1, b2) -> bool:
    """True se os segmentos a1-a2 e b1-b2 se cruzam (interseccao propria)."""
    def orient(p, q, r):
        return (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])

    d1 = orient(b1, b2, a1)
    d2 = orient(b1, b2, a2)
    d3 = orient(a1, a2, b1)
    d4 = orient(a1, a2, b2)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))
