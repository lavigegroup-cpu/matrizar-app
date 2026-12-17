"""Validadores PES: pre-export (delegado) + pos-export (header + roundtrip)."""
from __future__ import annotations

from ..common.validation import validar_pre_export
from .constants import ROUNDTRIP_TOLERANCE_MM
from .reader import checar_header_pes


class PESPreExportValidator:
    def validate(self, pattern) -> tuple[list[str], list[str]]:
        errs, warns = validar_pre_export(pattern)
        # renomeia codigos genericos para o namespace PES
        m = {
            "DST_SEQUENCE_INVALID": "PES_PATTERN_NOT_READY",
            "DST_PATTERN_NOT_READY": "PES_PATTERN_NOT_READY",
            "DST_MISSING_END": "PES_HEADER_INVALID",
            "EXPORT_MISSING_END": "PES_HEADER_INVALID",
            "EXPORT_COORD_INVALID": "PES_COORDINATE_OUT_OF_RANGE",
        }
        return (
            sorted({m.get(e, e) for e in errs}),
            sorted({m.get(w, w) for w in warns}),
        )


def validar_pos_export_pes(
    raw: bytes, readback: dict, *, esperado_stitch: int, esperado_color_change: int,
    bounds_esperado_mm, deviation: dict, unit_mm: float,
) -> tuple[list[str], list[str]]:
    errors = list(checar_header_pes(raw))
    warnings: list[str] = []

    if readback["stitch_count"] != esperado_stitch:
        # PES pode fundir/rebalancear stitches de controle -> tolera pequena folga
        if abs(readback["stitch_count"] - esperado_stitch) > max(4, esperado_stitch // 200):
            errors.append("PES_ROUNDTRIP_MISMATCH")
    if readback["color_change_count"] != esperado_color_change:
        warnings.append("PES_ROUNDTRIP_MISMATCH")

    bw, bh = bounds_esperado_mm[2], bounds_esperado_mm[3]
    dw = readback["bounds_units"][2] * unit_mm
    dh = readback["bounds_units"][3] * unit_mm
    if abs(bw - dw) > ROUNDTRIP_TOLERANCE_MM + 0.2 or abs(bh - dh) > ROUNDTRIP_TOLERANCE_MM + 0.2:
        errors.append("PES_ROUNDTRIP_MISMATCH")

    if deviation["max_mm"] > ROUNDTRIP_TOLERANCE_MM:
        warnings.append("PES_QUANTIZATION_HIGH")
    if deviation.get("unmatched", 0) > max(2, deviation["compared"] // 200):
        errors.append("PES_ROUNDTRIP_MISMATCH")
    return sorted(set(errors)), sorted(set(warnings))
