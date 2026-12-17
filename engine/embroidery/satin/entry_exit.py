"""Escolha de lado inicial e pontos de entrada/saida do satin."""
from __future__ import annotations

import math

from .pairing import SatinPair
from .types import StartSide


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def resolver_start_side(
    pares: list[SatinPair],
    start_side: StartSide,
    previous_position_mm: list[float] | None,
) -> bool:
    """Retorna left_first (bool)."""
    if start_side == StartSide.LEFT_FIRST:
        return True
    if start_side == StartSide.RIGHT_FIRST:
        return False
    # AUTO: comeca pelo rail cujo primeiro ponto esta mais perto da referencia
    if not pares:
        return True
    if previous_position_mm is not None:
        return _dist(pares[0].left, previous_position_mm) <= _dist(
            pares[0].right, previous_position_mm
        )
    # sem referencia: deterministico -> rail cujo 1o ponto e "menor" (x, depois y)
    return (pares[0].left[0], pares[0].left[1]) <= (pares[0].right[0], pares[0].right[1])


def lados_do_percurso(pares: list[SatinPair], left_first: bool) -> tuple[str, str]:
    """(start_side, end_side) como 'left'/'right'."""
    if not pares:
        return "left", "left"
    start = "left" if left_first else "right"
    n = len(pares)
    # o ultimo par termina no lado oposto ao que comecou nesse par
    ultimo_left_first = left_first if (n - 1) % 2 == 0 else not left_first
    end = "right" if ultimo_left_first else "left"
    return start, end
