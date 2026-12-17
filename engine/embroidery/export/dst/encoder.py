"""DSTWriter: stream adaptado (unidades DST) -> bytes .dst.

Wrapper isolado sobre pyembroidery. Nada do nosso pattern depende das classes da lib.
"""
from __future__ import annotations

import io

import pyembroidery

_MAP = {
    "STITCH": pyembroidery.STITCH,
    "JUMP": pyembroidery.JUMP,
}


def escrever_dst(items: list[tuple[str, int, int]], design_name: str) -> bytes:
    p = pyembroidery.EmbPattern()
    p.metadata("name", design_name[:16] or "MATRIZ")

    for kind, xu, yu in items:
        if kind in _MAP:
            p.add_stitch_absolute(_MAP[kind], float(xu), float(yu))
        elif kind == "COLOR_CHANGE":
            p.add_command(pyembroidery.COLOR_CHANGE)
        elif kind == "STOP":
            p.add_command(pyembroidery.STOP)
        elif kind == "END":
            p.add_command(pyembroidery.END)

    if not items or items[-1][0] != "END":
        p.add_command(pyembroidery.END)

    buf = io.BytesIO()
    # trim_at=0 -> nao injeta jumps de trim automaticos (nosso adapter ja tratou TRIM)
    pyembroidery.write_dst(p, buf, {"trim_at": 0})
    return buf.getvalue()
