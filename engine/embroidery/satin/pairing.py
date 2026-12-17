"""Rails + pareamento transversal: para cada amostra da centerline, os dois lados."""
from __future__ import annotations

import math
from dataclasses import dataclass

from shapely.geometry import MultiPolygon, Polygon

from .geometry import (
    comprimentos_acumulados,
    interpolar,
    normal_de,
    raio_ate_borda,
    tangente_no_arco,
)


@dataclass
class SatinPair:
    center: tuple[float, float]
    left: tuple[float, float]
    right: tuple[float, float]
    width_mm: float
    tangent: tuple[float, float]
    normal: tuple[float, float]
    curvature: float
    s: float
    touched_hole: bool = False


def curvaturas_centerline(centerline: list[list[float]]) -> list[float]:
    """Curvatura aproximada por vertice (1/mm): angulo de virada / vizinhanca."""
    n = len(centerline)
    k = [0.0] * n
    for i in range(1, n - 1):
        a, b, c = centerline[i - 1], centerline[i], centerline[i + 1]
        v1 = (b[0] - a[0], b[1] - a[1])
        v2 = (c[0] - b[0], c[1] - b[1])
        n1 = math.hypot(*v1)
        n2 = math.hypot(*v2)
        if n1 < 1e-9 or n2 < 1e-9:
            continue
        cos = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
        ang = math.acos(cos)
        k[i] = ang / ((n1 + n2) / 2.0)
    return k


def construir_pares(
    centerline: list[list[float]],
    posicoes: list[float],
    poly: Polygon | MultiPolygon,
    settings,
) -> tuple[list[SatinPair], list[str]]:
    """Constroi os pares com continuidade left/right (nao troca de lado em curva)."""
    acc = comprimentos_acumulados(centerline)
    kvert = curvaturas_centerline(centerline)
    minx, miny, maxx, maxy = poly.bounds
    raio_max = math.hypot(maxx - minx, maxy - miny) + 5.0

    pares: list[SatinPair] = []
    warnings: list[str] = []
    prev_left: tuple[float, float] | None = None
    prev_right: tuple[float, float] | None = None

    for s in posicoes:
        c = tuple(interpolar(centerline, acc, s))
        tan = tangente_no_arco(centerline, acc, s, delta=max(0.3, settings.spacing_mm))
        nrm = normal_de(tan)
        neg = (-nrm[0], -nrm[1])

        dL, pL, holeL = raio_ate_borda(c, nrm, poly, raio_max)
        dR, pR, holeR = raio_ate_borda(c, neg, poly, raio_max)
        if pL is None or pR is None:
            warnings.append("SATIN_CENTERLINE_INVALID")
            continue

        # continuidade: mantem pL do mesmo lado do pL anterior
        if prev_left is not None:
            cand = [(pL, pR), (pR, pL)]
            def custo(par):
                a, b = par
                return (
                    (a[0] - prev_left[0]) ** 2 + (a[1] - prev_left[1]) ** 2
                    + (b[0] - prev_right[0]) ** 2 + (b[1] - prev_right[1]) ** 2
                )
            pL, pR = min(cand, key=custo)
            if (pL, pR) != cand[0]:
                warnings.append("__swap__")

        w = math.hypot(pL[0] - pR[0], pL[1] - pR[1])
        idx = min(len(kvert) - 1, max(0, _idx_vertice(acc, s)))
        pares.append(
            SatinPair(
                center=c, left=pL, right=pR, width_mm=w,
                tangent=tan, normal=nrm, curvature=kvert[idx], s=s,
                touched_hole=bool(holeL or holeR),
            )
        )
        prev_left, prev_right = pL, pR

    _clamp_picos_de_canto(pares, settings)
    return pares, warnings


def _clamp_picos_de_canto(pares: list[SatinPair], settings) -> None:
    """Cantos criam 'picos' de largura (raio cruza a quina). Limita a largura local
    a um multiplo da mediana em vez de bloquear a coluna inteira."""
    if len(pares) < 5:
        return
    larguras = sorted(p.width_mm for p in pares if p.width_mm > 0)
    if not larguras:
        return
    mediana = larguras[len(larguras) // 2]
    limite = max(settings.preferred_max_width_mm, mediana * 2.5)
    for p in pares:
        if p.width_mm > limite and p.width_mm > 0:
            alvo = min(p.width_mm, mediana * 1.3)
            cx, cy = p.center
            nx, ny = p.normal
            p.left = (cx + nx * alvo / 2, cy + ny * alvo / 2)
            p.right = (cx - nx * alvo / 2, cy - ny * alvo / 2)
            p.width_mm = alvo


def _idx_vertice(acc: list[float], s: float) -> int:
    lo, hi = 0, len(acc) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if acc[mid] <= s:
            lo = mid + 1
        else:
            hi = mid
    return lo
