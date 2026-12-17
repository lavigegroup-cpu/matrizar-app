"""Infraestrutura de calibracao fisica (Fase 13A).

Gera um Kit de Calibracao (geometrias tecnicas -> pattern -> export) + manifest +
ficha de avaliacao + ZIP. NAO altera nenhum preset. NAO ha auto-learning: feedback
fisico so vira CalibrationSuggestion para revisao humana (Fase 13B).
"""
from ..version import CALIBRATION_VERSION, VALIDATION_STATUS
from .geometries import kit_v1_samples
from .ficha import CRITERIOS, DEFEITOS, montar_ficha_html
from .kit import gerar_kit
from .suggestions import gerar_sugestoes
from .zip_kit import montar_zip

__all__ = [
    "CALIBRATION_VERSION",
    "VALIDATION_STATUS",
    "kit_v1_samples",
    "gerar_kit",
    "montar_zip",
    "montar_ficha_html",
    "gerar_sugestoes",
    "CRITERIOS",
    "DEFEITOS",
]
