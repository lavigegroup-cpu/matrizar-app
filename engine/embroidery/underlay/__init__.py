"""Underlay (Fase 8): camada base sob o top stitching. Sem tie-in/tie-off ainda."""
from .generator import generate_underlay
from .types import UnderlayResult, UnderlaySettings, UnderlayStrategy
from .validation import validar_underlay

__all__ = [
    "generate_underlay",
    "validar_underlay",
    "UnderlaySettings",
    "UnderlayResult",
    "UnderlayStrategy",
]
