"""PES readback: validacao independente de header + leitura via pyembroidery."""
from __future__ import annotations

import pyembroidery

from ..common.pyemb_bridge import ler
from .constants import PES_MIN_BYTES, PES_SIGNATURE


def checar_header_pes(raw: bytes) -> list[str]:
    problemas: list[str] = []
    if len(raw) < PES_MIN_BYTES:
        problemas.append("PES_HEADER_INVALID")
        return problemas
    if not raw.startswith(PES_SIGNATURE):
        problemas.append("PES_HEADER_INVALID")
    # offset para o bloco PEC (bytes 8..12, little-endian) deve caber no arquivo
    try:
        pec_off = int.from_bytes(raw[8:12], "little")
        if not (0 < pec_off < len(raw)):
            problemas.append("PES_HEADER_INVALID")
    except Exception:  # noqa: BLE001
        problemas.append("PES_HEADER_INVALID")
    return problemas


def ler_pes(raw: bytes) -> dict:
    return ler(pyembroidery.read_pes, raw)
