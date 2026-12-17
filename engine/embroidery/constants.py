"""Constantes numericas centralizadas do motor de bordado. Sem numeros magicos soltos."""
from __future__ import annotations

# Menor segmento aceitavel (mm). Abaixo disso e ruido numerico.
GEOMETRY_EPSILON_MM = 0.05

# Defaults de running ainda NAO calibrados fisicamente.
UNVERIFIED_DEFAULTS = True

# Nada foi validado em maquina real ainda.
PHYSICAL_VALIDATION_PENDING = True
