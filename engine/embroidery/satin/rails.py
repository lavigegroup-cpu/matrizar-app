"""Rails (bordas esquerda/direita) da coluna satin — derivados dos pares."""
from __future__ import annotations

from .geometry import segmentos_cruzam
from .pairing import SatinPair


def extrair_rails(pares: list[SatinPair]) -> dict:
    return {
        "left": [[p.left[0], p.left[1]] for p in pares],
        "right": [[p.right[0], p.right[1]] for p in pares],
    }


def detectar_rail_crossing(pares: list[SatinPair]) -> int:
    """Conta cruzamentos incoerentes entre segmentos transversais consecutivos."""
    cruz = 0
    for i in range(len(pares) - 1):
        a = pares[i]
        b = pares[i + 1]
        if segmentos_cruzam(a.left, a.right, b.left, b.right):
            cruz += 1
    return cruz
