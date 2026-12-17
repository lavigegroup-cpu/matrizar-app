"""Resolucao do angulo de preenchimento (FIXED obrigatorio; AUTO deterministico)."""
from __future__ import annotations

from .geometry import principal_axis_angle
from .types import AngleMode


def resolver_angulo(geom, settings) -> tuple[float, str]:
    """Retorna (angulo_graus 0..180, origem: 'fixed'|'auto')."""
    if settings.angle_mode == AngleMode.AUTO:
        pa = principal_axis_angle(geom)
        # tatami perpendicular ao eixo dominante costuma ler melhor
        return round((pa + 90.0) % 180.0, 3), "auto"
    return round(float(settings.angle_deg) % 180.0, 3), "fixed"
