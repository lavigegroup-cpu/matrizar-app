"""Running stitch profissional (Fase 5 — embroidery-v2-running).

Linhas abertas/fechadas, contornos, centerlines, curvas, cantos, seam deterministico,
reverse, single/double/triple. Sem satin/fill/underlay.
"""
from .generator import eh_fechada, generate_running, subdividir
from .types import (
    EntryStrategy,
    RunKind,
    RunningSettings,
    RunningStitchRequest,
    RunningStitchResult,
    SeamStrategy,
)

__all__ = [
    "generate_running",
    "subdividir",
    "eh_fechada",
    "RunningSettings",
    "RunningStitchRequest",
    "RunningStitchResult",
    "SeamStrategy",
    "EntryStrategy",
    "RunKind",
]
