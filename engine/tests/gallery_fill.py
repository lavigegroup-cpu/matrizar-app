"""Galeria interna da Fase 6: fill / tatami para os 30 fixtures.

Legenda: contorno cinza-escuro · buracos brancos · scanlines cinza-claro ·
STITCH pretos (linha + ponto) · JUMP vermelho tracejado · verde = entrada ·
quadrado vermelho = saida.

Uso (de /engine):  python -m tests.gallery_fill   -> engine/_gallery/fill.html
"""
from __future__ import annotations

import base64
import io
import math
import os

from shapely.geometry import Polygon

from embroidery.commands import CommandType
from embroidery.fill import FillRequest, FillSettings, generate_fill
from embroidery.fill.geometry import centro, rotacionar_geom
from embroidery.fill.scanlines import linhas_y
from tests.fill_fixtures import ANGLES, FIXTURES

SAIDA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_gallery")
BOX = 260
PAD = 14


def _poly(n):
    p = FIXTURES[n]
    return p if p.is_valid else p.buffer(0)


def _render(poly, r, angle) -> str:
    from PIL import Image, ImageDraw

    minx, miny, maxx, maxy = poly.bounds
    for p in r.points:
        minx = min(minx, p.x_mm); miny = min(miny, p.y_mm)
        maxx = max(maxx, p.x_mm); maxy = max(maxy, p.y_mm)
    w = max(maxx - minx, 1e-3)
    h = max(maxy - miny, 1e-3)
    esc = (BOX - 2 * PAD) / max(w, h)

    img = Image.new("RGB", (BOX, BOX), (251, 247, 242))
    d = ImageDraw.Draw(img, "RGBA")

    def tela(x, y):
        return (PAD + (x - minx) * esc, PAD + (y - miny) * esc)

    # contorno + buracos
    for g in (poly.geoms if poly.geom_type == "MultiPolygon" else [poly]):
        d.polygon([tela(*c) for c in g.exterior.coords], outline=(90, 80, 74, 255))
        for anel in g.interiors:
            d.polygon([tela(*c) for c in anel.coords], fill=(251, 247, 242, 255), outline=(200, 60, 60, 200))

    # scanlines (no frame de preenchimento, rotacionadas de volta so p/ desenhar)
    try:
        origem = centro(poly)
        frame = rotacionar_geom(poly, -angle, origem)
        fminx, fminy, fmaxx, fmaxy = frame.bounds
        for y in linhas_y(fminy, fmaxy, max(r.row_spacing_mm, 0.3)):
            a = rotacionar_geom(Polygon([(fminx, y - 1e-4), (fmaxx, y - 1e-4), (fmaxx, y + 1e-4), (fminx, y + 1e-4)]), angle, origem)
            cs = list(a.exterior.coords)
            d.line([tela(*cs[0]), tela(*cs[1])], fill=(210, 200, 190, 120), width=1)
    except Exception:  # noqa: BLE001
        pass

    # STITCH / JUMP
    ultimo = None
    for c in r.commands:
        if c.type == CommandType.JUMP:
            p = tela(c.x_mm, c.y_mm)
            if ultimo:
                _dash(d, ultimo, p, (200, 40, 40, 200))
            ultimo = p
            continue
        if c.type == CommandType.STITCH:
            p = tela(c.x_mm, c.y_mm)
            if ultimo:
                d.line([ultimo, p], fill=(20, 20, 20, 220), width=1)
            d.ellipse([p[0] - 1.3, p[1] - 1.3, p[0] + 1.3, p[1] + 1.3], fill=(20, 20, 20, 255))
            ultimo = p

    if r.points:
        ex, ey = tela(*r.entry_point_mm)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(0, 150, 80, 255))
        xx, xy = tela(*r.exit_point_mm)
        d.rectangle([xx - 4, xy - 4, xx + 4, xy + 4], outline=(200, 40, 40, 255), width=2)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _dash(d, a, b, cor, traco=4, gap=3):
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    if dist < 1e-6:
        return
    ux, uy = (b[0] - a[0]) / dist, (b[1] - a[1]) / dist
    s = 0.0
    while s < dist:
        e = min(dist, s + traco)
        d.line([(a[0] + ux * s, a[1] + uy * s), (a[0] + ux * e, a[1] + uy * e)], fill=cor, width=1)
        s = e + gap


def gerar() -> str:
    os.makedirs(SAIDA, exist_ok=True)
    linhas = []
    for nome, _ in FIXTURES.items():
        poly = _poly(nome)
        ang = ANGLES.get(nome, 0.0)
        r = generate_fill(FillRequest(polygon=poly, settings=FillSettings(row_spacing_mm=0.6, angle_deg=ang), object_id=1, thread_color_id=0))
        meta = (
            f"rows: <b>{r.row_count}</b> · stitches: <b>{r.stitch_count}</b> · jumps: {r.jump_count}<br>"
            f"angulo: {r.angle_deg}° · row spacing: {r.row_spacing_mm:.2f} mm<br>"
            f"area: {r.fill_area_mm2:.1f} mm² · caminho: {r.path_length_mm:.1f} mm<br>"
            f"travel interno: {r.internal_travel_mm:.1f} mm<br>"
            f"ponto min/med/max: {r.min_stitch_length_mm:.2f} / {r.avg_stitch_length_mm:.2f} / {r.max_stitch_length_mm:.2f} mm<br>"
            f"avisos: {', '.join(r.warnings) or '—'}"
        )
        img = _render(poly, r, ang)
        linhas.append(
            f"<tr><td style='font:12px system-ui;vertical-align:top;max-width:250px'><b>{nome}</b><br>{meta}</td>"
            f"<td><img style='width:{BOX}px;border:1px solid #ccc' src='data:image/png;base64,{img}'></td></tr>"
        )
    doc = (
        "<!doctype html><meta charset=utf-8><title>Galeria Fase 6 — fill / tatami</title>"
        "<h1 style='font:600 20px system-ui'>Fase 6 — Fill / tatami</h1>"
        "<p style='font:13px system-ui;color:#555'>Contorno cinza · buracos brancos · "
        "scanlines claras · STITCH pretos · JUMP vermelho tracejado · verde = entrada · "
        "quadrado vermelho = saida. Sem satin/underlay/compensacao/export.</p>"
        "<table cellpadding=8 style='border-collapse:collapse'>" + "".join(linhas) + "</table>"
    )
    caminho = os.path.join(SAIDA, "fill.html")
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return caminho


if __name__ == "__main__":
    print("Galeria gerada em:", gerar())
