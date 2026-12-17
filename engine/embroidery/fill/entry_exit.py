"""Entrada/saida do fill. Sem sequenciamento global — estrategia simples e deterministica."""
from __future__ import annotations

import math


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def escolher_reverse(
    primeiro_ponto: tuple[float, float] | None,
    ultimo_ponto: tuple[float, float] | None,
    referencia: list[float] | None,
) -> bool:
    """True se conviria inverter a ordem das carreiras (entrada mais perto da referencia)."""
    if referencia is None or primeiro_ponto is None or ultimo_ponto is None:
        return False
    return _dist(ultimo_ponto, referencia) < _dist(primeiro_ponto, referencia)
