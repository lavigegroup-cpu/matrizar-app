"""Fill / tatami (Fase 6 — embroidery-v3-fill).

Polygon + holes -> scanlines -> clipping -> pontos -> serpentina + stagger + travel
-> STITCH/JUMP no EmbroideryPattern neutro. Sem satin/underlay/compensacao/export.
"""
from .angle import resolver_angulo
from .generator import generate_fill
from .spacing import density_to_row_spacing, nivel_para_row_spacing, row_spacing_to_density
from .types import (
    AngleMode,
    FillRequest,
    FillResult,
    FillSettings,
    TravelStrategy,
)

__all__ = [
    "generate_fill",
    "resolver_angulo",
    "density_to_row_spacing",
    "row_spacing_to_density",
    "nivel_para_row_spacing",
    "FillSettings",
    "FillRequest",
    "FillResult",
    "TravelStrategy",
    "AngleMode",
]
