"""Estatisticas de comprimento de ponto + desvio do caminho original + warnings."""
from __future__ import annotations

import math

from ..geometry import StitchPoint

# limiares (mm) — nao calibrados fisicamente
CURTO_DEMAIS_MM = 0.6
LONGO_DEMAIS_MM = 6.0
FRACAO_CURTOS_EXCESSIVA = 0.25


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    xs = sorted(vals)
    i = min(len(xs) - 1, max(0, int(round(p / 100.0 * (len(xs) - 1)))))
    return xs[i]


def estatisticas(points: list[StitchPoint], closed: bool) -> dict:
    if len(points) < 2:
        return {
            "min": 0.0, "max": 0.0, "avg": 0.0, "p50": 0.0, "p95": 0.0,
            "segments": 0, "short_fraction": 0.0,
        }
    segs: list[float] = []
    for i in range(len(points) - 1):
        segs.append(points[i].distance_to(points[i + 1]))
    if closed and len(points) >= 3:
        segs.append(points[-1].distance_to(points[0]))
    curtos = sum(1 for d in segs if d < CURTO_DEMAIS_MM)
    return {
        "min": min(segs),
        "max": max(segs),
        "avg": sum(segs) / len(segs),
        "p50": _pct(segs, 50),
        "p95": _pct(segs, 95),
        "segments": len(segs),
        "short_fraction": curtos / len(segs),
    }


def avisos_de_comprimento(stats: dict, settings) -> list[str]:
    w: list[str] = []
    if stats["segments"] == 0:
        return ["PATH_DEGENERATE"]
    if stats["min"] < min(CURTO_DEMAIS_MM, settings.min_stitch_length_mm * 0.75):
        w.append("STITCH_TOO_SHORT")
    if stats["max"] > max(LONGO_DEMAIS_MM, settings.max_stitch_length_mm * 1.05):
        w.append("STITCH_TOO_LONG")
    if stats["short_fraction"] > FRACAO_CURTOS_EXCESSIVA:
        w.append("EXCESSIVE_SHORT_STITCHES")
    return w


MAX_AMOSTRAS_DESVIO = 400


def desvio_do_caminho(
    points: list[StitchPoint], origem: list[list[float]], closed: bool
) -> tuple[float, float]:
    """max/mean distancia de amostras do caminho ORIGINAL ate a polyline gerada.

    Usa shapely (C) e limita o numero de amostras — O(amostras), nao O(n^2).
    """
    if len(points) < 2 or len(origem) < 2:
        return 0.0, 0.0
    from shapely.geometry import LineString, Point

    ger = [(p.x_mm, p.y_mm) for p in points]
    if closed and len(ger) >= 3:
        ger = ger + [ger[0]]
    try:
        linha = LineString(ger)
    except Exception:  # noqa: BLE001
        return 0.0, 0.0

    src = LineString([(p[0], p[1]) for p in origem])
    L = src.length
    if L <= 0:
        return 0.0, 0.0
    n = min(MAX_AMOSTRAS_DESVIO, max(8, len(origem)))
    desvios = []
    for k in range(n + 1):
        pt = src.interpolate(L * k / n)
        desvios.append(linha.distance(Point(pt.x, pt.y)))
    return max(desvios), sum(desvios) / len(desvios)


def _dist_ponto_segmento(p, a, b) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    d2 = dx * dx + dy * dy
    if d2 < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
