"""Satin stitch (Fase 7 — embroidery-v4-satin).

NARROW_REGION + centerline -> coluna satin (rails, pareamento, zig-zag, splits,
curvas, cantos, taper). Sem underlay/compensacao/sequenciamento/export.
"""
from .generator import generate_satin
from .types import (
    CornerStrategy,
    SatinRequest,
    SatinResult,
    SatinSettings,
    StartSide,
)

__all__ = [
    "generate_satin",
    "SatinSettings",
    "SatinRequest",
    "SatinResult",
    "CornerStrategy",
    "StartSide",
]
