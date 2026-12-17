"""Deteccao de cantos e posicoes obrigatorias de ponto."""
from __future__ import annotations

from .geometry import _angulo_curva, comprimentos_acumulados


def detectar_cantos(
    pts: list[list[float]],
    threshold_deg: float,
    sharp_deg: float,
    closed: bool = False,
) -> tuple[list[int], list[int]]:
    """Retorna (indices_de_canto, indices_de_canto_agudo)."""
    n = len(pts)
    cantos: list[int] = []
    agudos: list[int] = []
    if n < 3:
        return cantos, agudos
    faixa = range(n) if closed else range(1, n - 1)
    for i in faixa:
        a = pts[(i - 1) % n]
        b = pts[i]
        c = pts[(i + 1) % n]
        ang = _angulo_curva(a, b, c)
        if ang >= threshold_deg:
            cantos.append(i)
            if ang >= sharp_deg:
                agudos.append(i)
    return cantos, agudos


def posicoes_obrigatorias(
    pts: list[list[float]], cantos: list[int]
) -> list[float]:
    """Comprimento de arco de cada vertice-canto — o resample deve pousar um ponto exatamente ali."""
    acc = comprimentos_acumulados(pts)
    return sorted({acc[i] for i in cantos if 0 <= i < len(acc)})
