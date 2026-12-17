"""PES writer: wrapper isolado sobre pyembroidery.write_pes."""
from __future__ import annotations

import pyembroidery

from ..common.pyemb_bridge import escrever


def escrever_pes(stream_items, palette_hex) -> bytes:
    return escrever(pyembroidery.write_pes, stream_items, palette_hex)
