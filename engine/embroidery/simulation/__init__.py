"""Simulacao final (Fase 10): interpreta pattern.global_commands.

Sem PES/DST/JEF, sem pyembroidery, sem calibracao fisica. Preview final = so STITCH.
"""
from .generator import simular_pattern, timeline_compacta
from .types import (
    MachineTimingProfile,
    SimulationEvent,
    SimulationResult,
    SimulationState,
)
from .validation import validar_simulacao

__all__ = [
    "simular_pattern",
    "timeline_compacta",
    "validar_simulacao",
    "MachineTimingProfile",
    "SimulationState",
    "SimulationEvent",
    "SimulationResult",
]
