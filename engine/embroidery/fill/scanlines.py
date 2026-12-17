"""Geracao das scanlines (linhas paralelas) no frame de preenchimento (horizontal)."""
from __future__ import annotations


def linhas_y(miny: float, maxy: float, row_spacing_mm: float) -> list[float]:
    """Coordenadas Y das carreiras, centradas na regiao, cobrindo [miny, maxy]."""
    if row_spacing_mm <= 0:
        raise ValueError("row_spacing_invalido")
    altura = maxy - miny
    if altura <= 0:
        return []
    n = max(1, int(round(altura / row_spacing_mm)))
    # centraliza: sobra dividida nas duas pontas
    usado = n * row_spacing_mm
    y0 = miny + (altura - usado) / 2.0 + row_spacing_mm / 2.0
    return [y0 + i * row_spacing_mm for i in range(n)]


def estimar_pontos(area_mm2: float, row_spacing_mm: float, target_len_mm: float) -> int:
    """Estimativa grosseira de STITCHes antes de rodar o fill completo."""
    if row_spacing_mm <= 0 or target_len_mm <= 0 or area_mm2 <= 0:
        return 0
    return int(area_mm2 / (row_spacing_mm * target_len_mm))
