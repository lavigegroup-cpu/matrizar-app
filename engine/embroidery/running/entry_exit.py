"""Escolha de ponto de entrada/saida do objeto. Sem sequenciamento global (Fase 5)."""
from __future__ import annotations

from .curvature import curvatura_por_vertice, janela_suavizada
from .geometry import _dist
from .types import EntryStrategy


def _bbox_cantos(pts: list[list[float]]) -> list[list[float]]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return [
        [min(xs), min(ys)],
        [max(xs), min(ys)],
        [max(xs), max(ys)],
        [min(xs), max(ys)],
    ]


def escolher_indice(
    pts: list[list[float]],
    estrategia: EntryStrategy,
    referencia: list[float] | None = None,
    closed: bool = False,
) -> int:
    n = len(pts)
    if n == 0:
        return 0
    if estrategia == EntryStrategy.START_OF_PATH:
        return 0
    if estrategia == EntryStrategy.NEAREST_BBOX_CORNER:
        alvo = referencia
        if alvo is None:
            alvo = _bbox_cantos(pts)[0]
        return min(range(n), key=lambda i: _dist(pts[i], alvo))
    if estrategia == EntryStrategy.LOW_CURVATURE:
        k = janela_suavizada(curvatura_por_vertice(pts, closed=closed), raio=1)
        return min(range(n), key=lambda i: (round(k[i], 6), pts[i][0], pts[i][1]))
    return 0
