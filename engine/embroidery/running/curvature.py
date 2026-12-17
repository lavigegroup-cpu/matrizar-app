"""Analise de curvatura aproximada ao longo de um caminho (deterministica)."""
from __future__ import annotations

import math

from .geometry import _angulo_curva, _dist


def curvatura_por_vertice(pts: list[list[float]], closed: bool = False) -> list[float]:
    """Curvatura aproximada (1/mm) em cada vertice: turn_angle_rad / meia-vizinhanca.

    Extremidades de path aberto -> 0. Fechado -> usa vizinhos circulares.
    """
    n = len(pts)
    k = [0.0] * n
    if n < 3:
        return k
    for i in range(n):
        if not closed and (i == 0 or i == n - 1):
            continue
        a = pts[(i - 1) % n]
        b = pts[i]
        c = pts[(i + 1) % n]
        ang = math.radians(_angulo_curva(a, b, c))
        viz = (_dist(a, b) + _dist(b, c)) / 2.0
        k[i] = ang / viz if viz > 1e-6 else 0.0
    return k


def janela_suavizada(k: list[float], raio: int = 1) -> list[float]:
    if raio <= 0 or len(k) < 3:
        return list(k)
    out = []
    n = len(k)
    for i in range(n):
        lo = max(0, i - raio)
        hi = min(n, i + raio + 1)
        janela = k[lo:hi]
        out.append(sum(janela) / len(janela))
    return out


def resumo(k: list[float]) -> tuple[float, float]:
    if not k:
        return 0.0, 0.0
    return max(k), sum(k) / len(k)


def curvatura_no_arco(
    pts: list[list[float]], acc: list[float], s: float, k_vert: list[float]
) -> float:
    """Curvatura interpolada no comprimento de arco `s`."""
    L = acc[-1]
    if L <= 0:
        return 0.0
    s = max(0.0, min(L, s))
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
    return k_vert[j - 1] * (1 - t) + k_vert[j] * t
