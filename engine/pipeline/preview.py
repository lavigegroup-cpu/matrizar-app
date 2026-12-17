"""Etapa K: previews raster (processada e regioes)."""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw

from .types import ProcessedArtwork


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def preview_processado(rgba_quant: np.ndarray) -> bytes:
    """PNG limpo do resultado processado, preservando transparencia."""
    return _png(Image.fromarray(rgba_quant, mode="RGBA"))


def preview_sobre_fundo(rgba_quant: np.ndarray, fundo=(251, 247, 241)) -> bytes:
    """Mesma arte composta sobre o creme do app (para telas onde alpha atrapalha)."""
    base = Image.new("RGBA", (rgba_quant.shape[1], rgba_quant.shape[0]), (*fundo, 255))
    base.alpha_composite(Image.fromarray(rgba_quant, mode="RGBA"))
    return _png(base.convert("RGB"))


def preview_regioes(artwork: ProcessedArtwork) -> bytes:
    """Overlay de debug/admin: cada regiao pintada e numerada. Nao e para a usuaria."""
    w, h = artwork.width, artwork.height
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img, "RGBA")
    for r in artwork.regions:
        if len(r.polygon) >= 3:
            pts = [(float(x), float(y)) for x, y in r.polygon]
            try:
                rgb = tuple(int(r.color[i : i + 2], 16) for i in (1, 3, 5))
            except ValueError:
                rgb = (120, 120, 120)
            draw.polygon(pts, fill=(*rgb, 150), outline=(40, 40, 40, 255))
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            draw.text((cx - 3, cy - 5), str(r.id), fill=(20, 20, 20, 255))
    return _png(img)
