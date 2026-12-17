"""JEF readback: validacao independente de header + leitura via pyembroidery."""
from __future__ import annotations

import pyembroidery

from ..common.pyemb_bridge import ler
from .constants import JEF_HEADER_MIN_OFFSET, JEF_MIN_BYTES


def checar_header_jef(raw: bytes) -> list[str]:
    problemas: list[str] = []
    if len(raw) < JEF_MIN_BYTES:
        problemas.append("JEF_HEADER_INVALID")
        return problemas
    off = int.from_bytes(raw[0:4], "little")
    if not (JEF_HEADER_MIN_OFFSET <= off <= len(raw)):
        problemas.append("JEF_HEADER_INVALID")
    # contagem de cores (bytes 24..28) deve ser plausivel
    try:
        ncolors = int.from_bytes(raw[24:28], "little")
        if ncolors > 255:
            problemas.append("JEF_HEADER_INVALID")
    except Exception:  # noqa: BLE001
        problemas.append("JEF_HEADER_INVALID")
    return problemas


def ler_jef(raw: bytes) -> dict:
    return ler(pyembroidery.read_jef, raw)
