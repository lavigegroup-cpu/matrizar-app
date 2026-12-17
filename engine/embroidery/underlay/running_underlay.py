"""Utilitario comum: reamostra uma polyline por comprimento de arco (para os 'walks')."""
from __future__ import annotations

import math


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def reamostrar(polyline: list[list[float]], passo: float, min_len: float = 0.6) -> list[list[float]]:
    limpo: list[list[float]] = []
    for p in polyline:
        if not limpo or _dist(limpo[-1], p) > 1e-6:
            limpo.append([float(p[0]), float(p[1])])
    if len(limpo) < 2:
        return limpo
    acc = [0.0]
    for i in range(1, len(limpo)):
        acc.append(acc[-1] + _dist(limpo[i - 1], limpo[i]))
    L = acc[-1]
    if L <= min_len:
        return [limpo[0], limpo[-1]]
    n = max(1, round(L / passo))
    saida = [limpo[0]]
    for k in range(1, n):
        s = L * k / n
        j = 1
        while j < len(acc) and acc[j] < s:
            j += 1
        seg = acc[j] - acc[j - 1]
        t = 0.0 if seg < 1e-9 else (s - acc[j - 1]) / seg
        a, b = limpo[j - 1], limpo[j]
        saida.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
    saida.append(limpo[-1])
    return saida


def comprimento(pts: list[list[float]]) -> float:
    return sum(_dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
