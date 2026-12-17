"""Galeria interna da Fase 4: ORIGINAL | PROCESSADA | PATTERN (tecnico) + metricas.

O preview PATTERN ja sobrepoe: poligonos coloridos, buracos, bounding boxes,
centerlines e os pontos de running experimental (verde = inicio de objeto).

Uso (a partir de /engine):  python -m tests.gallery_pattern
Gera engine/_gallery/pattern.html  (dev-only, nunca servido).
"""
from __future__ import annotations

import base64
import html
import os

from embroidery.build import build_pattern
from pipeline.run import processar
from tests.geo_artworks import ARTWORKS, _png_do_artwork
from tests.make_fixtures import DIR as IMG_DIR, gerar_todas

SAIDA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_gallery")


def _img(b64: str, w: int = 210) -> str:
    return f'<img style="width:{w}px;background:#f4efe8;border:1px solid #ccc" src="data:image/png;base64,{b64}">'


def _b64_arquivo(caminho: str) -> str:
    with open(caminho, "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def _linha_metricas(out: dict) -> str:
    m = out["metrics"]
    v = out["validation"]
    cls = {}
    for o in out["pattern"]["objects"]:
        c = o["analysis"]["classification"]
        cls[c] = cls.get(c, 0) + 1
    return (
        f"objetos: <b>{m['object_count']}</b><br>"
        + "<br>".join(f"{k}: {n}" for k, n in sorted(cls.items()))
        + f"<br>running exp.: {m['running_stitch_count']} pontos"
        + f"<br>comandos: {m['command_count']}"
        + f"<br>avisos: {m['warning_count']}"
        + f"<br>validacao: {'OK' if v['ok'] else 'ERRO'} "
        + f"({len(v['warnings'])} warn)"
        + f"<br>build: {m['build_ms']} ms"
    )


def _linha(nome: str, original_b64: str, processada_b64: str | None, out: dict) -> str:
    proc = _img(processada_b64) if processada_b64 else "<i>(sintetico)</i>"
    return (
        "<tr>"
        f"<td style='font:12px system-ui;vertical-align:top;max-width:210px'><b>{html.escape(nome)}</b><br>{_linha_metricas(out)}</td>"
        f"<td>{_img(original_b64)}</td>"
        f"<td>{proc}</td>"
        f"<td>{_img(out['tech_preview_png_base64'], 260)}</td>"
        "</tr>"
    )


def gerar() -> str:
    os.makedirs(SAIDA, exist_ok=True)
    linhas = []

    # 1) fixtures geometricas (artwork direto)
    for nome, art in ARTWORKS.items():
        h_mm = 80.0 * art["height_px"] / art["width_px"]
        out = build_pattern(
            art, 80.0, h_mm, fabric="algodao", style="automatico",
            processed_checksum="geo:" + nome,
        )
        linhas.append(_linha("[geo] " + nome, _png_do_artwork(art), None, out))

    # 2) fixtures de imagem (passam pela pipeline de imagem)
    gerar_todas()
    for nome in sorted(os.listdir(IMG_DIR)):
        r = processar(open(os.path.join(IMG_DIR, nome), "rb").read())
        pa = r["processed_artwork"]
        h_mm = 100.0 * pa["height_px"] / pa["width_px"]
        out = build_pattern(
            pa, 100.0, h_mm, fabric="algodao", style="automatico",
            processed_checksum=r["input_checksum"],
        )
        linhas.append(
            _linha("[img] " + nome, _b64_arquivo(os.path.join(IMG_DIR, nome)),
                   r["preview"]["png_base64"], out)
        )

    doc = (
        "<!doctype html><meta charset=utf-8><title>Galeria Fase 4 — EmbroideryPattern</title>"
        "<h1 style='font:600 20px system-ui'>Fase 4 — EmbroideryPattern (representacao interna)</h1>"
        "<p style='font:13px system-ui;color:#555'>Uso interno. PATTERN mostra poligonos, "
        "buracos, bounding boxes, centerlines e running experimental (ponto verde = inicio). "
        "Sem satin/fill/underlay/export.</p>"
        "<table cellpadding=8 style='border-collapse:collapse'>"
        "<tr style='font:600 12px system-ui'><td>Metricas</td><td>Original</td>"
        "<td>Processada</td><td>Pattern (tecnico)</td></tr>"
        + "".join(linhas)
        + "</table>"
    )
    caminho = os.path.join(SAIDA, "pattern.html")
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return caminho


if __name__ == "__main__":
    print("Galeria gerada em:", gerar())
