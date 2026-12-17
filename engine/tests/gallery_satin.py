"""Galeria interna da Fase 7: coluna satin para os 40 fixtures.

Legenda: contorno cinza · centerline pontilhada · rail esquerdo azul · rail direito
laranja · zig-zag preto · verde = entrada · quadrado vermelho = saida.

Uso (de /engine):  python -m tests.gallery_satin   -> engine/_gallery/satin.html
"""
from __future__ import annotations

import base64
import io
import math
import os

from embroidery.commands import CommandType
from embroidery.satin import SatinRequest, SatinSettings, StartSide, generate_satin
from embroidery.satin.pairing import construir_pares, curvaturas_centerline
from embroidery.satin.centerline import preparar_centerline, reamostrar_centerline
from tests.satin_fixtures import FIXTURES, MODES

SAIDA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_gallery")
BOX = 260
PAD = 14


def _render(fx, r) -> str:
    from PIL import Image, ImageDraw

    poly = fx["polygon"]
    pts_all = [c for g in ([poly] if poly.geom_type == "Polygon" else poly.geoms) for c in g.exterior.coords]
    pts_all += [(p.x_mm, p.y_mm) for p in r.points]
    pts_all += [list(p) for p in fx["centerline_mm"]]
    xs = [p[0] for p in pts_all]
    ys = [p[1] for p in pts_all]
    w = max(max(xs) - min(xs), 1e-3)
    h = max(max(ys) - min(ys), 1e-3)
    esc = (BOX - 2 * PAD) / max(w, h)

    img = Image.new("RGB", (BOX, BOX), (251, 247, 242))
    d = ImageDraw.Draw(img, "RGBA")

    def tela(x, y):
        return (PAD + (x - min(xs)) * esc, PAD + (y - min(ys)) * esc)

    for g in ([poly] if poly.geom_type == "Polygon" else poly.geoms):
        d.polygon([tela(*c) for c in g.exterior.coords], outline=(120, 110, 104, 255))
        for anel in g.interiors:
            d.polygon([tela(*c) for c in anel.coords], fill=(251, 247, 242, 255), outline=(200, 60, 60, 200))

    # centerline
    cl = fx["centerline_mm"]
    if len(cl) >= 2:
        d.line([tela(*p) for p in cl], fill=(150, 140, 130, 200), width=1)

    # rails
    if r.rails["left"]:
        d.line([tela(*p) for p in r.rails["left"]], fill=(30, 90, 200, 240), width=2)
    if r.rails["right"]:
        d.line([tela(*p) for p in r.rails["right"]], fill=(220, 130, 20, 240), width=2)

    # zig-zag
    ultimo = None
    for c in r.commands:
        if c.type == CommandType.STITCH:
            p = tela(c.x_mm, c.y_mm)
            if ultimo:
                d.line([ultimo, p], fill=(20, 20, 20, 210), width=1)
            ultimo = p
    if r.points:
        d.ellipse([*_c(tela(*r.entry_point_mm), -4), *_c(tela(*r.entry_point_mm), 4)], fill=(0, 150, 80, 255))
        ex = tela(*r.exit_point_mm)
        d.rectangle([ex[0] - 4, ex[1] - 4, ex[0] + 4, ex[1] + 4], outline=(200, 40, 40, 255), width=2)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _c(pt, d):
    return (pt[0] + d, pt[1] + d)


def gerar() -> str:
    os.makedirs(SAIDA, exist_ok=True)
    linhas = []
    for nome, fx in FIXTURES.items():
        poly = fx["polygon"]
        if not poly.is_valid:
            poly = poly.buffer(0)
            fx = {**fx, "polygon": poly}
        md = MODES.get(nome, {})
        r = generate_satin(
            SatinRequest(
                polygon=poly, centerline_mm=fx["centerline_mm"], branched=fx.get("branched", False),
                settings=SatinSettings(spacing_mm=0.45), object_id=1, thread_color_id=0,
                reverse=md.get("reverse", False),
                start_side=StartSide(md["start_side"]) if "start_side" in md else StartSide.AUTO,
            )
        )
        if r.stitch_count == 0:
            meta = f"<b>BLOQUEADO</b><br>{', '.join(r.warnings)}"
            img = _render(fx, r)
        else:
            meta = (
                f"pares: <b>{r.pair_count}</b> · stitches: <b>{r.stitch_count}</b> · splits: {r.split_count}<br>"
                f"largura min/med/max: {r.width_min_mm:.2f} / {r.width_avg_mm:.2f} / {r.width_max_mm:.2f} mm<br>"
                f"spacing: {r.spacing_mm:.2f} mm · caminho: {r.path_length_mm:.1f} mm<br>"
                f"start/end: {r.start_side}/{r.end_side} · taper: {r.taper_start}/{r.taper_end}<br>"
                f"ajustes de curva: {r.curve_adjustments}<br>"
                f"avisos: {', '.join(r.warnings) or '—'}"
            )
            img = _render(fx, r)
        linhas.append(
            f"<tr><td style='font:12px system-ui;vertical-align:top;max-width:250px'><b>{nome}</b><br>{meta}</td>"
            f"<td><img style='width:{BOX}px;border:1px solid #ccc' src='data:image/png;base64,{img}'></td></tr>"
        )
    doc = (
        "<!doctype html><meta charset=utf-8><title>Galeria Fase 7 — satin</title>"
        "<h1 style='font:600 20px system-ui'>Fase 7 — Satin stitch</h1>"
        "<p style='font:13px system-ui;color:#555'>Contorno cinza · centerline · rail "
        "esquerdo <b style='color:#1e5ac8'>azul</b> · rail direito "
        "<b style='color:#dc8214'>laranja</b> · zig-zag preto · verde = entrada · "
        "quadrado vermelho = saida. Colunas ambiguas ficam BLOQUEADAS (PENDING).</p>"
        "<table cellpadding=8 style='border-collapse:collapse'>" + "".join(linhas) + "</table>"
    )
    caminho = os.path.join(SAIDA, "satin.html")
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return caminho


if __name__ == "__main__":
    print("Galeria gerada em:", gerar())
