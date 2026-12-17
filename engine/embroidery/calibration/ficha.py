"""Ficha de avaliacao fisica (HTML imprimivel) do Kit de Calibracao."""
from __future__ import annotations

import html

ESCALA = ["1", "2", "3", "4", "5"]
CRITERIOS = ["COBERTURA", "ESTABILIDADE DO TECIDO", "DEFINICAO", "DEFORMACAO", "ACABAMENTO"]
DEFEITOS = [
    "FABRIC_PUCKERING", "POOR_COVERAGE", "EXCESSIVE_DENSITY", "THREAD_BREAK", "LOOPING",
    "SATIN_GAPS", "SATIN_TOO_TIGHT", "EDGE_MISALIGNMENT", "DETAIL_LOST", "HOLE_CLOSED",
    "STITCHES_VISIBLE", "UNDERLAY_VISIBLE", "EXCESSIVE_RIGIDITY", "SHAPE_DISTORTED",
    "TRAVEL_VISIBLE", "OTHER",
]


def montar_ficha_html(manifest: dict, samples: list[dict]) -> str:
    e = html.escape
    cab = (
        f"Kit de Calibracao — {e(manifest['calibration_version'])} · "
        f"tecido {e(manifest['fabric'])} · formato {e(manifest['format']).upper()}"
    )
    linhas = [f"""<!doctype html><meta charset="utf-8">
<title>{cab}</title>
<style>
 body{{font:13px/1.5 system-ui,Arial;margin:24px;color:#222}}
 h1{{font-size:18px}} h2{{font-size:14px;margin:18px 0 6px}}
 table{{border-collapse:collapse;width:100%;margin:6px 0}}
 td,th{{border:1px solid #bbb;padding:4px 6px;text-align:left;vertical-align:top}}
 .amostra{{page-break-inside:avoid;border:1px solid #ccc;border-radius:8px;padding:10px;margin:10px 0}}
 .g{{color:#666}} .chk{{font-family:monospace}}
 @media print{{ .amostra{{border-color:#999}} }}
</style>
<h1>{cab}</h1>
<p class="g">Maquina: {e(str(manifest.get('machine')))} · linha {e(manifest['thread'])} ·
 agulha {e(manifest['needle'])} · estabilizador {e(manifest['stabilizer'])}</p>
<h2>Checklist fisico (antes de bordar)</h2>
<p class="chk">[ ] tecido correto &nbsp; [ ] estabilizador &nbsp; [ ] linha &nbsp;
 [ ] agulha &nbsp; [ ] bastidor &nbsp; [ ] tensao/config &nbsp; [ ] velocidade</p>
<p class="g">Observacoes durante o bordado (obrigatorio):</p>
<p>____________________________________________________________________________</p>
"""]

    for s in samples:
        crit = "".join(
            f"<tr><td>{e(c)}</td>"
            + "".join(f"<td>[ ] {n}</td>" for n in ESCALA)
            + "</tr>"
            for c in CRITERIOS
        )
        defs = " &nbsp; ".join(f"[ ] {e(d)}" for d in DEFEITOS)
        linhas.append(f"""
<div class="amostra">
 <h2>{e(s['test_id'])} — {e(s['label'])} <span class="g">({e(s['group'])} · {e(s['stitch_type'])})</span></h2>
 <p class="g">O que observar: {e(s['observe'] or '-')}</p>
 <p class="g">Planejado: {s['planned_width_mm']} × {s['planned_height_mm']} mm ·
  pontos {s.get('stitch_count')} · export {"OK" if s['export_ok'] else "FALHOU"}</p>
 <table>{crit}</table>
 <p>Defeitos observados: {defs}</p>
 <table>
  <tr><td>Largura planejada (mm)</td><td>{s['planned_width_mm']}</td>
      <td>Largura fisica medida (mm)</td><td>[ ______ ]</td></tr>
  <tr><td>Altura planejada (mm)</td><td>{s['planned_height_mm']}</td>
      <td>Altura fisica medida (mm)</td><td>[ ______ ]</td></tr>
 </table>
 <p>Resultado: [ ] APROVADO &nbsp; [ ] PRECISA AJUSTAR &nbsp; [ ] REPROVADO</p>
 <p>Comentario: ____________________________________________________________</p>
 <p class="g chk">pattern {e(s['pattern_checksum'][:16])} · export {e(s['export_checksum'][:16])}
  · arquivo {e(s['filename'])}</p>
</div>""")

    return "".join(linhas)
