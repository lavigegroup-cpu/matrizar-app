"""JEF writer: wrapper isolado sobre pyembroidery.write_jef."""
from __future__ import annotations

import pyembroidery

from ..common.pyemb_bridge import escrever


def escrever_jef(stream_items, palette_hex) -> bytes:
    return escrever(pyembroidery.write_jef, stream_items, palette_hex)
