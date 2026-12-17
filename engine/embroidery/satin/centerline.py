"""Preparacao e validacao da centerline para o satin."""
from __future__ import annotations

from shapely.geometry import LineString, MultiPolygon, Polygon

from ..running.geometry import limpar_caminho
from .geometry import comprimentos_acumulados, interpolar


def preparar_centerline(
    centerline_mm: list[list[float]],
    poly: Polygon | MultiPolygon,
    epsilon_mm: float,
) -> tuple[list[list[float]] | None, str | None]:
    """Retorna (centerline_limpa, motivo_invalida). Nao gera satin se invalida."""
    if not centerline_mm or len(centerline_mm) < 2:
        return None, "SATIN_CENTERLINE_INVALID"

    limpa = limpar_caminho(
        [[float(p[0]), float(p[1])] for p in centerline_mm], epsilon_mm, 22.0
    )
    if len(limpa) < 2:
        return None, "SATIN_CENTERLINE_INVALID"

    # a centerline precisa ficar majoritariamente dentro da regiao
    ls = LineString(limpa)
    dentro = ls.intersection(poly.buffer(epsilon_mm * 4))
    if ls.length > 1e-6 and dentro.length < ls.length * 0.7:
        return None, "SATIN_CENTERLINE_INVALID"

    return limpa, None


def reamostrar_centerline(
    centerline: list[list[float]],
    settings,
    curvaturas,
) -> list[float]:
    """Posicoes de comprimento de arco onde vao os pares do satin.

    Espacamento adaptado por curvatura: quanto mais fechada a curva, menor o avanco.
    """
    acc = comprimentos_acumulados(centerline)
    L = acc[-1]
    if L <= settings.min_spacing_mm:
        return [L * 0.5]

    # margem para nao amostrar exatamente nas pontas (raio ficaria colinear com o cap)
    margem = min(L * 0.25, max(settings.epsilon_mm * 4, settings.spacing_mm * 0.5))
    pos = [margem]
    s = margem
    guarda = 0
    limite = int(L / settings.min_spacing_mm) + 32
    while s < L - settings.min_spacing_mm * 0.5 and guarda < limite:
        guarda += 1
        k = _curvatura_no_arco(acc, curvaturas, s)
        passo = settings.spacing_mm
        if settings.curve_adaptation_enabled and k > 0:
            fator = 1.0 / (1.0 + settings.curve_gain * k * settings.spacing_mm)
            fator = max(settings.curve_spacing_factor, min(1.0, fator))
            passo = max(settings.min_spacing_mm, settings.spacing_mm * fator)
        passo = min(passo, settings.max_spacing_mm)
        prox = s + passo
        if prox >= L - margem:
            break
        pos.append(prox)
        s = prox
    if L - margem - pos[-1] > settings.min_spacing_mm * 0.5:
        pos.append(L - margem)
    return pos


def _curvatura_no_arco(acc, curvaturas, s):
    if not curvaturas:
        return 0.0
    lo, hi = 0, len(acc) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if acc[mid] <= s:
            lo = mid + 1
        else:
            hi = mid
    j = min(lo, len(curvaturas) - 1)
    return curvaturas[j]
