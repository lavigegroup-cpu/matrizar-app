"""Limpeza de caminho, comprimento acumulado e interpolacao por comprimento de arco."""
from __future__ import annotations

import math

Ponto = tuple[float, float]


def finito(pts: list[list[float]]) -> bool:
    for p in pts:
        if len(p) < 2 or not (math.isfinite(p[0]) and math.isfinite(p[1])):
            return False
    return True


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _angulo_curva(a, b, c) -> float:
    """Angulo de mudanca de direcao no vertice b (graus). 0 = reto, 180 = volta."""
    v1 = (b[0] - a[0], b[1] - a[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    if n1 < 1e-9 or n2 < 1e-9:
        return 0.0
    cos = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
    return math.degrees(math.acos(cos))


def limpar_caminho(
    pts: list[list[float]], epsilon_mm: float, preservar_cantos_deg: float = 25.0
) -> list[list[float]]:
    """Remove duplicados/segmentos quase-zero e ruido microscopico, mantendo cantos.

    Um vertice colinear (mudanca de direcao < preservar_cantos_deg) cujo segmento
    seguinte e menor que epsilon pode ser removido. Um vertice de canto nunca.
    """
    if len(pts) < 2:
        return [list(map(float, p[:2])) for p in pts]

    # 1) tira duplicados consecutivos
    base: list[list[float]] = [[float(pts[0][0]), float(pts[0][1])]]
    for p in pts[1:]:
        q = [float(p[0]), float(p[1])]
        if _dist(base[-1], q) > 1e-9:
            base.append(q)
    if len(base) < 2:
        return base

    # 2) remove vertices colineares com segmento minusculo
    saida = [base[0]]
    i = 1
    while i < len(base) - 1:
        anterior = saida[-1]
        atual = base[i]
        prox = base[i + 1]
        seg = _dist(anterior, atual)
        canto = _angulo_curva(anterior, atual, prox) >= preservar_cantos_deg
        if seg < epsilon_mm and not canto:
            i += 1  # descarta `atual`
            continue
        saida.append(atual)
        i += 1
    saida.append(base[-1])

    # 3) ultimo segmento minusculo (path aberto): funde o penultimo
    if len(saida) >= 3 and _dist(saida[-2], saida[-1]) < epsilon_mm:
        canto = _angulo_curva(saida[-3], saida[-2], saida[-1]) >= preservar_cantos_deg
        if not canto:
            saida.pop(-2)
    return saida


def comprimentos_acumulados(pts: list[list[float]]) -> list[float]:
    acc = [0.0]
    for i in range(1, len(pts)):
        acc.append(acc[-1] + _dist(pts[i - 1], pts[i]))
    return acc


def interpolar(pts: list[list[float]], acc: list[float], s: float) -> list[float]:
    """Ponto no comprimento de arco `s` (0..L). Clampa fora do intervalo."""
    L = acc[-1]
    if s <= 0:
        return list(pts[0])
    if s >= L:
        return list(pts[-1])
    # busca o segmento
    lo, hi = 0, len(acc) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if acc[mid] <= s:
            lo = mid + 1
        else:
            hi = mid
    j = lo  # acc[j-1] <= s < acc[j]
    seg = acc[j] - acc[j - 1]
    t = 0.0 if seg < 1e-12 else (s - acc[j - 1]) / seg
    a, b = pts[j - 1], pts[j]
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def reverter(pts: list[list[float]]) -> list[list[float]]:
    return [list(p) for p in reversed(pts)]


def rotacionar_anel(pts: list[list[float]], indice: int) -> list[list[float]]:
    """Rotaciona um anel fechado para comecar em `indice` (assume pts[0]==pts[-1])."""
    if len(pts) < 3:
        return list(pts)
    corpo = pts[:-1] if _dist(pts[0], pts[-1]) < 1e-9 else pts
    n = len(corpo)
    i = indice % n
    novo = corpo[i:] + corpo[:i]
    novo.append(list(novo[0]))
    return novo
