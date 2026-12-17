"""Pull compensation (Fase 8). Opera sobre a geometria de bordado, nunca sobre a imagem."""
from .generator import compensar
from .types import (
    MAX_PULL_COMPENSATION_MM,
    CompensationResult,
    CompensationSettings,
)
from .validation import validar_compensacao

__all__ = [
    "compensar",
    "validar_compensacao",
    "CompensationSettings",
    "CompensationResult",
    "MAX_PULL_COMPENSATION_MM",
]
