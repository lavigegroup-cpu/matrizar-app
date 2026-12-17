"""Funcao de custo explicita + estimativa de tempo (spec 28-29, 57-60).

Pesos e velocidade sao heuristicos (UNVERIFIED_WEIGHTS / UNVERIFIED_ESTIMATE).
"""
from __future__ import annotations

from .types import (
    REF_COLOR_CHANGE_SEC,
    REF_JUMP_SEC,
    REF_TRIM_SEC,
)


def custo_sequencia(
    *, travel_distance_mm: float, jump_count: int, trim_count: int,
    color_change_count: int, settings,
) -> float:
    return (
        travel_distance_mm * settings.distance_cost
        + jump_count * settings.jump_cost
        + trim_count * settings.trim_cost
        + color_change_count * settings.color_change_cost
    )


def estimar_tempo_segundos(
    *, stitch_count: int, jump_count: int, trim_count: int,
    color_change_count: int, settings,
) -> float:
    vel = max(1.0, settings.ref_stitches_per_sec)
    return (
        stitch_count / vel
        + jump_count * REF_JUMP_SEC
        + trim_count * REF_TRIM_SEC
        + color_change_count * REF_COLOR_CHANGE_SEC
    )


def ganho_pct(naive: float, otimizado: float) -> float:
    if naive <= 0:
        return 0.0
    return max(0.0, (naive - otimizado) / naive * 100.0)
