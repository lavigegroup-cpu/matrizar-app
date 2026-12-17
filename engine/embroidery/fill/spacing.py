"""Conversao densidade <-> espacamento de carreira.

DEFINICAO NESTE ENGINE (documentada):
  `density_mm` = distancia, em milimetros, entre carreiras adjacentes do tatami
  (equivalente ao espacamento entre penetracoes ao longo de uma coluna).
  Menor `density_mm` => preenchimento mais denso (mais carreiras).

Para o tatami, `row_spacing_mm` = `density_mm` diretamente. A funcao existe para
tornar a relacao explicita e permitir mudar a regra depois sem cacar numeros.

Valores NAO calibrados fisicamente (UNVERIFIED_DEFAULTS). Calibracao real = Fase 13.
"""
from __future__ import annotations

DENSITY_MIN_MM = 0.25
DENSITY_MAX_MM = 1.2


def density_to_row_spacing(density_mm: float) -> float:
    d = float(density_mm)
    return max(DENSITY_MIN_MM, min(DENSITY_MAX_MM, d))


def row_spacing_to_density(row_spacing_mm: float) -> float:
    return float(row_spacing_mm)


# rotulos amigaveis (o frontend pode mostrar isto, sem expor mm)
NIVEIS = {
    "leve": 0.55,
    "normal": 0.42,
    "cheio": 0.32,
}


def nivel_para_row_spacing(nivel: str) -> float:
    return NIVEIS.get(nivel, NIVEIS["normal"])
