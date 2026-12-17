"""Validadores DST: pre-export (delegado) + pos-export (arquivo + roundtrip)."""
from __future__ import annotations

from ..common.validation import validar_pre_export
from .constants import (
    DST_HEADER_SIZE,
    DST_RECORD_SIZE,
    ROUNDTRIP_TOLERANCE_MM,
)


class DSTPreExportValidator:
    def validate(self, pattern) -> tuple[list[str], list[str]]:
        return validar_pre_export(pattern)


def validar_pos_export(
    raw: bytes,
    decoded: dict,
    *,
    esperado_stitch: int,
    esperado_jump: int,
    esperado_color_change: int,
    bounds_esperado_mm: list[float],
    deviation: dict,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if len(raw) < DST_HEADER_SIZE:
        errors.append("DST_INVALID_RECORD")
    corpo = len(raw) - DST_HEADER_SIZE
    if corpo % DST_RECORD_SIZE != 0:
        errors.append("DST_INVALID_RECORD")
    if not decoded.get("has_end"):
        errors.append("DST_MISSING_END")

    # STITCH deve bater exatamente (splits so inserem JUMP)
    if decoded["stitch_count"] != esperado_stitch:
        errors.append("DST_ROUNDTRIP_MISMATCH")
    if decoded["color_change_count"] != esperado_color_change:
        warnings.append("DST_ROUNDTRIP_MISMATCH")
    # jumps podem crescer por movement split — so avisa se DIMINUIREM
    if decoded["jump_count"] < esperado_jump:
        warnings.append("DST_ROUNDTRIP_MISMATCH")

    # dimensoes fisicas
    bw, bh = bounds_esperado_mm[2], bounds_esperado_mm[3]
    dw, dh = decoded["bounds_mm"][2], decoded["bounds_mm"][3]
    if abs(bw - dw) > ROUNDTRIP_TOLERANCE_MM + 0.1 or abs(bh - dh) > ROUNDTRIP_TOLERANCE_MM + 0.1:
        errors.append("DST_ROUNDTRIP_MISMATCH")

    if deviation["max_mm"] > ROUNDTRIP_TOLERANCE_MM:
        warnings.append("DST_QUANTIZATION_HIGH")
    if deviation.get("unmatched", 0) > 0:
        errors.append("DST_ROUNDTRIP_MISMATCH")

    return sorted(set(errors)), sorted(set(warnings))
