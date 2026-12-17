"""Tratamento de cantos/curvas fortes na coluna satin."""
from __future__ import annotations

import math

from .pairing import SatinPair


def angulo_virada(a: SatinPair, b: SatinPair, c: SatinPair) -> float:
    """Angulo (graus) entre as tangentes em a e c, no par b."""
    ta = a.tangent
    tc = c.tangent
    cos = max(-1.0, min(1.0, ta[0] * tc[0] + ta[1] * tc[1]))
    return math.degrees(math.acos(cos))


def classificar_cantos(pares: list[SatinPair], settings) -> tuple[list[int], list[int]]:
    """(indices_de_canto, indices_de_curva_muito_aguda)."""
    cantos: list[int] = []
    agudos: list[int] = []
    for i in range(1, len(pares) - 1):
        ang = angulo_virada(pares[i - 1], pares[i], pares[i + 1])
        if ang >= settings.corner_angle_threshold_deg:
            cantos.append(i)
            if ang >= settings.sharp_turn_threshold_deg:
                agudos.append(i)
    return cantos, agudos


def leque_no_canto(pares: list[SatinPair], idx: int, extra: int = 2) -> list[SatinPair]:
    """Distribui pares extra em leque pivotando no centro do canto (curva moderada).

    Compressao do lado interno e expansao do externo saem naturalmente do fato de
    left/right virem da geometria real — aqui so adensamos as penetracoes.
    """
    if idx <= 0 or idx >= len(pares) - 1:
        return [pares[idx]]
    a, b, c = pares[idx - 1], pares[idx], pares[idx + 1]
    saida: list[SatinPair] = []
    for k in range(1, extra + 1):
        t = k / (extra + 1)
        # interpola center/left/right entre a e c passando por b (quadratico simples)
        def q(p0, p1, p2, tt):
            u = 1 - tt
            return (
                u * u * p0[0] + 2 * u * tt * p1[0] + tt * tt * p2[0],
                u * u * p0[1] + 2 * u * tt * p1[1] + tt * tt * p2[1],
            )
        ce = q(a.center, b.center, c.center, t)
        le = q(a.left, b.left, c.left, t)
        ri = q(a.right, b.right, c.right, t)
        saida.append(
            SatinPair(
                center=ce, left=le, right=ri,
                width_mm=math.hypot(le[0] - ri[0], le[1] - ri[1]),
                tangent=b.tangent, normal=b.normal, curvature=b.curvature, s=b.s,
            )
        )
    return saida
