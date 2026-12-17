"""Constantes do formato Tajima DST (ver docs/dst-format.md)."""
from __future__ import annotations

DST_HEADER_SIZE = 512
DST_RECORD_SIZE = 3
DST_MAX_DELTA = 121          # |dx|, |dy| maximos por registro

# flags do 3o byte (b2) apos mascara 0xC3
B2_STITCH = 0x03            # ponto normal
B2_JUMP = 0x83              # movimento sem bordar
B2_COLOR_CHANGE = 0xC3      # troca de cor / stop de cor
B2_END = 0xF3              # fim do desenho (registro 0x00 0x00 0xF3)

# estrategia de TRIM: DST classico NAO tem registro de corte universal.
TRIM_STRATEGY_OMIT = "omit"          # nao emite nada; conta como warning
TRIM_STRATEGY_JUMP_MARKER = "jump"   # (nao usado por padrao) sequencia de jumps

DEFAULT_TRIM_STRATEGY = TRIM_STRATEGY_OMIT

# tolerancia de roundtrip: 1 unidade DST = 0.1 mm; toleramos 1 unidade de quantizacao
ROUNDTRIP_TOLERANCE_MM = 0.15
QUANTIZATION_WARN_MM = 0.075   # metade de um passo — acima disso avisa
