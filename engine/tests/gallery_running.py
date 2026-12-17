"""Galeria interna da Fase 5: para cada fixture de caminho, o running gerado.

Cinza = caminho original. Preto = pontos/segmentos de running. Verde = entrada.
Vermelho = saida. Azul (losango) = seam (paths fechados).

Uso (de /engine):  python -m tests.gallery_running   -> engine/_gallery/running.html
"""
from __future__ import annotations

import base64
import io
import os

from embroidery.running import RunningSettings, RunningStitchRequest, generate_running
from tests.running_fixtures import PATHS

SAIDA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_gallery")
BOX = 240
PAD = 16


def _render(path_mm, res) -> str:
    from PIL import Image, ImageDraw

    todos = list(path_mm) + [[p.x_mm, p.y_mm] for p in res.points]
    if not todos:
        todos = [[0, 0], [1, 1]]
    xs = [p[0] for p in todos]
    ys = [p[1] for p in todos]
    w = max(max(xs) - min(xs), 1e-3)
    h = max(max(ys) - min(ys), 1e-3)
    esc = (BOX - 2 * PAD) / max(w, h)

    img = Image.new("RGB", (BOX, BOX), (251, 247, 242))
    d = ImageDraw.Draw(img, "RGBA")

    def tela(p):
        return (PAD + (p[0] - min(xs)) * esc, PAD + (p[1] - min(ys)) * esc)

    # caminho original
    if len(path_mm) >= 2:
        d.line([tela(p) for p in path_mm], fill=(170, 160, 150, 255), width=3)

    pts = res.points
    for i in range(len(pts) - 1):
        d.line([tela([pts[i].x_mm, pts[i].y_mm]), tela([pts[i + 1].x_mm, pts[i + 1].y_mm])],
               fill=(20, 20, 20, 220), width=1)
    for p in pts:
        x, y = tela([p.x_mm, p.y_mm])
        d.ellipse([x - 1.7, y - 1.7, x + 1.7, y + 1.7], fill=(20, 20, 20, 255))

    if pts:
        ex, ey = tela(res.entry_point_mm)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(0, 150, 80, 255))
        xx, xy = tela(res.exit_point_mm)
        d.rectangle([xx - 4, xy - 4, xx + 4, xy + 4], outline=(200, 40, 40, 255), width=2)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def gerar() -> str:
    os.makedirs(SAIDA, exist_ok=True)
    linhas = []
    cfg = RunningSettings(target_stitch_length_mm=2.2, min_stitch_length_mm=0.8, max_stitch_length_mm=4.5)
    for nome, fx in PATHS.items():
        if nome == "25_invalido_nan":
            linhas.append(f"<tr><td><b>{nome}</b></td><td colspan=2><i>rejeitado (path nao finito) — esperado</i></td></tr>")
            continue
        req = RunningStitchRequest(
            path_mm=fx["path_mm"], closed=fx.get("closed", False),
            reverse=fx.get("reverse", False), settings=cfg, object_id=1, thread_color_id=0,
        )
        r = generate_running(req)
        meta = (
            f"pontos: <b>{r.stitch_count}</b><br>"
            f"comprimento: {r.path_length_mm:.1f} mm<br>"
            f"min/med/max: {r.min_actual_length_mm:.2f} / {r.avg_actual_length_mm:.2f} / {r.max_actual_length_mm:.2f} mm<br>"
            f"p95: {r.p95_length_mm:.2f} mm<br>"
            f"fechado: {r.closed} · seam: {r.seam_index} ({r.seam_strategy})<br>"
            f"cantos agudos: {r.sharp_corner_count} · adaptativos: +{r.adaptive_points_added}<br>"
            f"desvio max: {r.max_path_deviation_mm:.3f} mm<br>"
            f"avisos: {', '.join(r.warnings) or '—'}"
        )
        img = _render(fx["path_mm"], r)
        linhas.append(
            f"<tr><td style='font:12px system-ui;vertical-align:top;max-width:230px'><b>{nome}</b><br>{meta}</td>"
            f"<td><img style='width:{BOX}px;border:1px solid #ccc' src='data:image/png;base64,{img}'></td></tr>"
        )

    doc = (
        "<!doctype html><meta charset=utf-8><title>Galeria Fase 5 — running stitch</title>"
        "<h1 style='font:600 20px system-ui'>Fase 5 — Running stitch profissional</h1>"
        "<p style='font:13px system-ui;color:#555'>Cinza = caminho original · pretos = pontos gerados · "
        "verde = entrada · vermelho = saida. Sem satin/fill/underlay.</p>"
        "<table cellpadding=8 style='border-collapse:collapse'>" + "".join(linhas) + "</table>"
    )
    caminho = os.path.join(SAIDA, "running.html")
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return caminho


if __name__ == "__main__":
    print("Galeria gerada em:", gerar())
