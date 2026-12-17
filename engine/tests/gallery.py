"""Galeria visual interna: Original | Processada | Regioes para todas as fixtures.

Uso (a partir de /engine):
    python -m tests.gallery
Gera engine/_gallery/index.html  (nunca servido em producao).
"""
from __future__ import annotations

import base64
import html
import os

from pipeline.run import processar
from tests.make_fixtures import DIR, gerar_todas

SAIDA = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_gallery")


def _img(b64: str, w: int = 220) -> str:
    return f'<img style="width:{w}px;background:#eee;border:1px solid #ccc" src="data:image/png;base64,{b64}">'


def _orig_b64(nome: str) -> str:
    with open(os.path.join(DIR, nome), "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def gerar() -> str:
    gerar_todas()
    os.makedirs(SAIDA, exist_ok=True)
    linhas = []
    for nome in sorted(os.listdir(DIR)):
        r = processar(open(os.path.join(DIR, nome), "rb").read(), debug=False)
        a = r["analysis"]
        meta = (
            f"<b>{html.escape(nome)}</b><br>"
            f"complexidade: <b>{r['complexity']}</b><br>"
            f"cores detectadas: {r['detected_colors']} &rarr; usadas: {r['selected_colors']}<br>"
            f"fundo removido: {r['background_removed']}<br>"
            f"simplificacao: {r['simplification_level']}<br>"
            f"regioes: {len(r['regions'])} (ilhas removidas: {r['small_regions_removed']})<br>"
            f"edge={a['edge_density']:.3f} contraste={a['contrast']:.2f} "
            f"score={a['complexity_score']:.2f}<br>"
            f"tempo: {r['processing_metadata']['timings_ms']['total']} ms"
        )
        linhas.append(
            "<tr>"
            f"<td style='vertical-align:top;font:12px system-ui;max-width:230px'>{meta}</td>"
            f"<td>{_img(_orig_b64(nome))}</td>"
            f"<td>{_img(r['preview']['png_base64'])}</td>"
            f"<td>{_img(r['regions_preview']['png_base64'])}</td>"
            "</tr>"
        )
    doc = (
        "<!doctype html><meta charset=utf-8><title>Galeria interna — motor de imagem</title>"
        "<h1 style='font:600 20px system-ui'>Motor de imagem — Fase 3</h1>"
        "<p style='font:13px system-ui;color:#555'>Uso interno de desenvolvimento. "
        "Original | Processada | Regioes (debug).</p>"
        "<table cellpadding=8 style='border-collapse:collapse'>"
        "<tr style='font:600 12px system-ui'><td>Metadados</td><td>Original</td>"
        "<td>Processada</td><td>Regioes</td></tr>"
        + "".join(linhas)
        + "</table>"
    )
    caminho = os.path.join(SAIDA, "index.html")
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return caminho


if __name__ == "__main__":
    print("Galeria gerada em:", gerar())
