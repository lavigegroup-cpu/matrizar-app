"""Conversao mm <-> unidades DST + quantizacao determinista + transform de coordenadas.

DST usa passo de 0.1 mm (1 unidade DST = 0.1 mm). Nosso pattern usa mm, origem
top-left, X->direita, Y->baixo. O DST usa Y->cima; a transformacao e explicita aqui.
"""
from __future__ import annotations

import math

DST_UNIT_MM = 0.1                 # 1 unidade DST = 0.1 mm
DST_MAX_DELTA_UNITS = 121         # deslocamento maximo representavel por 1 registro (|dx|,|dy| <= 121)


def quantizar(v: float) -> int:
    """Round-half-away-from-zero deterministico (nao depende do banker's rounding)."""
    if v >= 0:
        return int(math.floor(v + 0.5))
    return int(math.ceil(v - 0.5))


def mm_to_dst_units(mm: float) -> int:
    return quantizar(mm / DST_UNIT_MM)


def dst_units_to_mm(u: int) -> float:
    return u * DST_UNIT_MM


class DSTCoordinateTransform:
    """Aplica recentragem (opcional) + inversao do eixo Y para o espaco DST.

    origem_x_mm / origem_y_mm sao subtraidos ANTES da conversao. Y e invertido
    (DST cresce para cima). Dimensoes fisicas sao preservadas.
    """

    def __init__(self, origem_x_mm: float = 0.0, origem_y_mm: float = 0.0, flip_y: bool = True):
        self.origem_x_mm = origem_x_mm
        self.origem_y_mm = origem_y_mm
        self.flip_y = flip_y

    def to_dst_units(self, x_mm: float, y_mm: float) -> tuple[int, int]:
        x = x_mm - self.origem_x_mm
        y = y_mm - self.origem_y_mm
        if self.flip_y:
            y = -y
        return mm_to_dst_units(x), mm_to_dst_units(y)

    def to_writer_units(self, x_mm: float, y_mm: float) -> tuple[int, int]:
        """Unidades para alimentar o writer (pyembroidery), que aplica o flip de Y do DST."""
        return (
            mm_to_dst_units(x_mm - self.origem_x_mm),
            mm_to_dst_units(y_mm - self.origem_y_mm),
        )

    def writer_units_to_mm(self, x_u: int, y_u: int) -> tuple[float, float]:
        return (
            dst_units_to_mm(x_u) + self.origem_x_mm,
            dst_units_to_mm(y_u) + self.origem_y_mm,
        )

    def to_mm(self, x_u: int, y_u: int) -> tuple[float, float]:
        x = dst_units_to_mm(x_u) + self.origem_x_mm
        y = dst_units_to_mm(y_u)
        if self.flip_y:
            y = -y
        y += self.origem_y_mm
        return x, y

    def to_dict(self) -> dict:
        return {
            "origem_x_mm": round(self.origem_x_mm, 4),
            "origem_y_mm": round(self.origem_y_mm, 4),
            "flip_y": self.flip_y,
            "dst_unit_mm": DST_UNIT_MM,
        }


def split_movement(dx_u: int, dy_u: int, max_delta: int = DST_MAX_DELTA_UNITS):
    """Divide um deslocamento grande em varios (preserva destino final exato)."""
    passos: list[tuple[int, int]] = []
    while abs(dx_u) > max_delta or abs(dy_u) > max_delta:
        sx = max(-max_delta, min(max_delta, dx_u))
        sy = max(-max_delta, min(max_delta, dy_u))
        passos.append((sx, sy))
        dx_u -= sx
        dy_u -= sy
    passos.append((dx_u, dy_u))
    return passos
