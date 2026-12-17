"""Zig-zag final da coluna satin a partir dos pares.

Convencao documentada:
  Para o par i, com `start_side = left`, a sequencia visita
    left_i, (splits_i...), right_i
  e o segmento right_i -> left_{i+1} avanca ~spacing_mm ao longo da centerline.
  Com `start_side = right`, inverte left/right em cada par.
  `reverse` inverte a ordem dos pares (o start_side e recomputado).
"""
from __future__ import annotations

import math

from .pairing import SatinPair
from .splits import pontos_do_par


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def gerar_zigzag(
    pares: list[SatinPair],
    settings,
    left_first: bool,
) -> tuple[list[tuple[float, float]], int, list[str]]:
    """Retorna (pontos, split_count, warnings)."""
    pts: list[tuple[float, float]] = []
    split_total = 0
    warnings: list[str] = []

    for i, par in enumerate(pares):
        a = par.left if left_first else par.right
        b = par.right if left_first else par.left
        travessia, nsplit = pontos_do_par(a, b, par.width_mm, i, settings)
        split_total += nsplit

        # guarda micro-stitch no lado interno da curva: so pula quando o avanco
        # ao longo do rail fica MUITO abaixo do spacing (bunching real), nao no
        # avanco normal (~spacing).
        if pts and _dist(pts[-1], travessia[0]) < settings.min_spacing_mm * 0.55:
            travessia = travessia[1:]
            warnings.append("SATIN_INNER_MICROSTITCH")
        pts.extend(travessia)

        # checa comprimento maximo de STITCH dentro da travessia
        for k in range(len(travessia) - 1):
            if _dist(travessia[k], travessia[k + 1]) > settings.max_stitch_length_mm + 1e-6:
                warnings.append("SATIN_STITCH_TOO_LONG")

        left_first = not left_first  # alterna o lado a cada par -> zig-zag

    return pts, split_total, sorted(set(warnings))
