"""Sequenciamento global (Fase 9): compoe global_commands a partir dos objetos planejados.

NAO recalcula pontos internos. Sem PES/DST/JEF, sem pyembroidery, sem tie-in/tie-off.
"""
from .generator import sequenciar
from .types import (
    GlobalSequenceResult,
    ObjectRouteCandidate,
    SequenceConstraint,
    SequenceSettings,
)
from .validation import validar_sequencia_global

__all__ = [
    "sequenciar",
    "validar_sequencia_global",
    "SequenceSettings",
    "SequenceConstraint",
    "ObjectRouteCandidate",
    "GlobalSequenceResult",
]
