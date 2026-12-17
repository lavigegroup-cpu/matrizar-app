"""Reamostragem por comprimento de arco com alvo adaptativo a curvatura + cantos."""
from __future__ import annotations

import math

from .curvature import curvatura_no_arco
from .geometry import comprimentos_acumulados, interpolar
from .types import RunningSettings


def _sem_micro_gaps(
    positions: list[float], min_len: float, must: set[float], L: float, closed: bool
) -> list[float]:
    """Funde posicoes separadas por menos de min_len (mantendo primeiro/ultimo e cantos)."""
    if len(positions) < 3:
        return positions
    fim = positions[-1]
    out = [positions[0]]
    for p in positions[1:]:
        if p - out[-1] < min_len:
            if p in must and out[-1] not in must and out[-1] != positions[0]:
                out[-1] = p  # canto obrigatorio vence
            continue
        out.append(p)
    # garante que o ultimo ponto real do path continue presente
    if out[-1] != fim:
        if len(out) >= 2 and out[-1] not in must and fim - out[-2] >= min_len:
            out[-1] = fim
        else:
            out.append(fim)
    return out


def _alvo_local(target: float, kloc: float, s: RunningSettings) -> float:
    if not s.curve_adaptation_enabled or kloc <= 0:
        return target
    factor = 1.0 / (1.0 + s.curve_gain * kloc * target)
    factor = max(s.min_curve_target_frac, min(1.0, factor))
    return max(s.min_stitch_length_mm, target * factor)


def reamostrar(
    pts: list[list[float]],
    settings: RunningSettings,
    k_vert: list[float],
    must_hit: list[float],
    closed: bool,
) -> dict:
    """Retorna dict com: positions (arc lengths), points, adaptive_points_added, uniform_count."""
    acc = comprimentos_acumulados(pts)
    L = acc[-1]
    target = settings.target_stitch_length_mm
    min_len = settings.min_stitch_length_mm
    max_len = settings.max_stitch_length_mm
    eps = settings.epsilon_mm

    if L <= min_len:
        pos = [0.0, L]
        return {
            "positions": pos,
            "points": [list(pts[0]), list(pts[-1])],
            "adaptive_points_added": 0,
            "uniform_count": 2,
        }

    fila = sorted(x for x in must_hit if eps < x < L - eps)
    positions = [0.0]
    s = 0.0
    guarda = 0
    limite = int(L / max(min_len, 1e-6)) + 16

    while s < L - min_len * 0.5 and guarda < limite:
        guarda += 1
        kloc = curvatura_no_arco(pts, acc, s, k_vert) if settings.curve_adaptation_enabled else 0.0
        passo = _alvo_local(target, kloc, settings)
        prox = s + passo

        # snap para canto obrigatorio dentro do proximo passo
        while fila and fila[0] <= s + eps:
            fila.pop(0)
        if fila and s + eps < fila[0] <= prox + eps:
            prox = fila.pop(0)

        # respeita o comprimento maximo
        if prox - s > max_len:
            prox = s + max_len

        if prox >= L - min_len * 0.5:
            break
        if prox - s < eps:  # nunca avanca zero
            prox = s + min_len
            if prox >= L - min_len * 0.5:
                break
        positions.append(prox)
        s = prox

    # fecha no fim
    if not closed:
        if L - positions[-1] < min_len and len(positions) >= 2:
            # funde ultimo, salvo se for canto obrigatorio
            if positions[-1] not in must_hit:
                positions.pop()
        positions.append(L)
    else:
        # path fechado: nao repetir o ponto inicial se criar microstitch
        if L - positions[-1] < min_len and len(positions) >= 2:
            positions.pop()
        # a "volta" ao inicio e implicita; nao adicionamos L (== ponto 0)

    positions = _sem_micro_gaps(positions, min_len, set(must_hit), L, closed)

    points = [interpolar(pts, acc, sp) for sp in positions]

    uniform_count = max(2, round(L / target) + (0 if closed else 1))
    adaptive_added = max(0, len(points) - uniform_count)

    return {
        "positions": positions,
        "points": points,
        "adaptive_points_added": adaptive_added,
        "uniform_count": uniform_count,
    }
