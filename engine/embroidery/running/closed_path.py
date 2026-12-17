"""Preparacao de caminhos fechados: escolha deterministica do seam (ponto de fechamento)."""
from __future__ import annotations

from .curvature import curvatura_por_vertice, janela_suavizada
from .geometry import _dist, rotacionar_anel
from .types import SeamStrategy


def _corpo(pts: list[list[float]]) -> list[list[float]]:
    if len(pts) >= 2 and _dist(pts[0], pts[-1]) < 1e-9:
        return pts[:-1]
    return list(pts)


def escolher_seam(pts: list[list[float]], estrategia: SeamStrategy) -> tuple[int, str]:
    corpo = _corpo(pts)
    n = len(corpo)
    if n < 3:
        return 0, SeamStrategy.PATH_START.value

    if estrategia == SeamStrategy.PATH_START:
        return 0, SeamStrategy.PATH_START.value

    if estrategia == SeamStrategy.LEFTMOST:
        idx = min(range(n), key=lambda i: (corpo[i][0], corpo[i][1]))
        return idx, SeamStrategy.LEFTMOST.value

    # LOW_CURVATURE (default): menor curvatura; empate -> mais a esquerda
    k = janela_suavizada(curvatura_por_vertice(corpo + [corpo[0]], closed=True)[:n], raio=1)
    melhor = min(range(n), key=lambda i: (round(k[i], 6), corpo[i][0], corpo[i][1]))
    return melhor, SeamStrategy.LOW_CURVATURE.value


def preparar_fechado(
    pts: list[list[float]], estrategia: SeamStrategy
) -> tuple[list[list[float]], int, str]:
    """Rotaciona o anel para comecar no seam. Retorna (anel_rotacionado, seam_index, estrategia)."""
    idx, nome = escolher_seam(pts, estrategia)
    rotacionado = rotacionar_anel(pts, idx)
    return rotacionado, idx, nome
