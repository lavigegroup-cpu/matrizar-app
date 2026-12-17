"""Classificacao do deslocamento interno entre segmentos/carreiras: STITCH ou JUMP."""
from __future__ import annotations

import math

from shapely.geometry import MultiPolygon, Polygon

from .geometry import segmento_dentro
from .types import TravelStrategy


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def classificar(
    a: tuple[float, float],
    b: tuple[float, float],
    poly: Polygon | MultiPolygon,
    settings,
) -> str:
    """Retorna 'stitch' (deslocamento pode ser bordado) ou 'jump'."""
    d = _dist(a, b)
    if d <= settings.epsilon_mm:
        return "stitch"
    if d > settings.max_internal_travel_mm:
        return "jump"
    if settings.travel_strategy == TravelStrategy.JUMP_IF_GAP:
        return "jump"
    # EDGE_CONNECT_IF_SAFE: costura so se a ligacao ficar dentro da regiao
    return "stitch" if segmento_dentro(a, b, poly, settings.epsilon_mm) else "jump"


def subdividir_travel(
    a: tuple[float, float], b: tuple[float, float], max_len: float
) -> list[tuple[float, float]]:
    """Pontos intermediarios para um travel-stitch longo (exclui a, inclui b)."""
    d = _dist(a, b)
    if d <= max_len:
        return [b]
    n = int(d / max_len) + 1
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
