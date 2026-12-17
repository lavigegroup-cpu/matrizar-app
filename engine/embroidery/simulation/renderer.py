"""Renderer estatico server-side (Pillow) da preview final — so STITCH commands.

Preserva proporcao fisica (mm). JUMP/TRIM nunca aparecem na preview normal.
"""
from __future__ import annotations

import base64
import io

from PIL import Image, ImageDraw

ALVO_PX = 720
MARGEM = 20
_FALLBACK = (150, 150, 150)


def _rgb(palette, cid):
    if cid is None or cid < 0 or cid >= len(palette):
        return _FALLBACK
    c = palette[cid]
    if isinstance(c, (list, tuple)) and len(c) >= 3:
        return (int(c[0]), int(c[1]), int(c[2]))
    hexs = getattr(c, "hex", None) or (c.get("hex") if isinstance(c, dict) else None)
    if hexs:
        hexs = hexs.lstrip("#")
        return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))
    return _FALLBACK


def render_final_png(
    events, palette, width_mm: float, height_mm: float,
    *, show_underlay: bool = False, only_underlay: bool = False,
    highlight: list | None = None,
) -> str:
    lado = max(width_mm, height_mm, 1e-6)
    s = (ALVO_PX - 2 * MARGEM) / lado
    W = int(width_mm * s) + 2 * MARGEM
    H = int(height_mm * s) + 2 * MARGEM
    img = Image.new("RGB", (max(W, 32), max(H, 32)), (250, 248, 244))
    d = ImageDraw.Draw(img, "RGBA")

    def tela(x, y):
        return (MARGEM + x * s, MARGEM + y * s)

    d.rectangle([tela(0, 0), tela(width_mm, height_mm)], outline=(210, 202, 192), width=1)

    prev = None
    prev_key = None
    for ev in events:
        if ev.type != "STITCH":
            if ev.type in ("JUMP", "TRIM", "COLOR_CHANGE", "STOP"):
                prev = None
            continue
        lay = ev.layer or "top"
        if lay == "underlay" and not (show_underlay or only_underlay):
            prev = ev.to
            continue
        if lay != "underlay" and only_underlay:
            prev = ev.to
            continue
        rgb = _rgb(palette, ev.thread_color_id)
        if lay == "underlay":
            cor = (*rgb, 90)
            wdt = 1
        else:
            cor = (*rgb, 235)
            wdt = 2
        key = (ev.object_id, lay, ev.thread_color_id)
        if prev is not None and prev_key == key:
            d.line([tela(*prev), tela(*ev.to)], fill=cor, width=wdt)
        # ponto de penetracao discreto
        px, py = tela(*ev.to)
        d.ellipse([px - 0.7, py - 0.7, px + 0.7, py + 0.7], fill=cor)
        prev = ev.to
        prev_key = key

    for hp in (highlight or []):
        hx, hy = tela(hp[0], hp[1])
        d.ellipse([hx - 4, hy - 4, hx + 4, hy + 4], outline=(220, 40, 40, 255), width=2)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()
