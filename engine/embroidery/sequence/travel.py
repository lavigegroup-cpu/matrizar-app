"""Decisao de travel entre objetos: SAFE_TRAVEL_STITCH | JUMP | JUMP+TRIM (spec 17-22).

Conservador: na duvida, JUMP. Travel stitch so em distancia curta, dentro de regiao
bordavel, sem atravessar hole.
"""
from __future__ import annotations

import math

from shapely.geometry import LineString, Point

SAFE = "SAFE_TRAVEL_STITCH"
JUMP = "JUMP"
JUMP_TRIM = "JUMP_TRIM"


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def classificar(exit_a, entry_b, geoms_por_obj, obj_b_id, settings) -> tuple[str, float]:
    d = _dist(exit_a, entry_b)

    if settings.allow_safe_travel_stitch and d <= settings.max_travel_stitch_mm:
        geom_b = geoms_por_obj.get(obj_b_id)
        seg = LineString([tuple(exit_a), tuple(entry_b)])
        seguro = True
        if geom_b is not None:
            try:
                # o segmento inteiro precisa ficar dentro da regiao de destino...
                if not geom_b.buffer(0.15).contains(seg):
                    seguro = False
                # ...e nao pode entrar num hole
                for g in (geom_b.geoms if geom_b.geom_type == "MultiPolygon" else [geom_b]):
                    for anel in g.interiors:
                        from shapely.geometry import Polygon as _P
                        if _P(anel).buffer(-0.05).intersects(seg):
                            seguro = False
            except Exception:  # noqa: BLE001
                seguro = False
        else:
            seguro = False
        if seguro:
            return SAFE, d

    if d >= settings.jump_trim_threshold_mm:
        return JUMP_TRIM, d
    return JUMP, d


def travel_stitch_points(exit_a, entry_b, settings) -> list[list[float]]:
    """Divide um travel curto em STITCHes que respeitam max_stitch_length_mm."""
    d = _dist(exit_a, entry_b)
    passo = max(0.5, settings.max_stitch_length_mm)
    n = max(1, int(math.ceil(d / passo)))
    pts = []
    for k in range(1, n + 1):
        t = k / n
        pts.append([exit_a[0] + (entry_b[0] - exit_a[0]) * t,
                    exit_a[1] + (entry_b[1] - exit_a[1]) * t])
    return pts
