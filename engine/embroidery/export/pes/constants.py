"""Constantes do formato PES (ver docs/pes-format.md).

Geramos PES versao 1 (assinatura ASCII "#PES0001"), com bloco PEC embutido — e a
versao mais amplamente compativel e a padrao do writer maduro (pyembroidery).
"""
from __future__ import annotations

PES_UNIT_MM = 0.1                 # 1 unidade = 0.1 mm
PES_MAX_DELTA = 2047             # deslocamento maximo por comando (12-bit) — split de JUMP
PES_SIGNATURE = b"#PES"
PES_MIN_BYTES = 32
PES_VERSION = "0001"

ROUNDTRIP_TOLERANCE_MM = 0.20
