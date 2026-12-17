"""Constantes do formato JEF / Janome (ver docs/jef-format.md).

Header: os primeiros 4 bytes (little-endian) sao o offset ate o inicio dos dados de
stitch. Deltas de stitch sao byte assinado (-127..127). Cores: indices da paleta Janome.
"""
from __future__ import annotations

JEF_UNIT_MM = 0.1                 # 1 unidade = 0.1 mm
JEF_MAX_DELTA = 127             # delta por comando (int8) — split de JUMP
JEF_MIN_BYTES = 116            # header minimo tipico
JEF_HEADER_MIN_OFFSET = 0x74

ROUNDTRIP_TOLERANCE_MM = 0.20

# modo de metadados de bastidor
HOOP_MODE_AUTO = "auto"
HOOP_MODE_NONE = "none"
