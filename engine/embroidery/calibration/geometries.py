"""Geometrias tecnicas controladas do Kit de Calibracao v1 (Fase 13A).

Cada teste devolve um ProcessedArtwork (mesmo formato do /build-pattern) + dimensao
fisica alvo (mm) + metadados. NADA aqui e desenho aleatorio — sao formas de
referencia para avaliar running / fill / satin / underlay / compensation / detalhe.
"""
from __future__ import annotations

import math

_PX = 400  # espaco px de cada artwork (escala uniforme -> mm no build)


def _region(rid, polygon, holes=None, color="#202020"):
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    return {
        "id": rid, "color": color, "area": 0,
        "bounding_box": [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)],
        "polygon": [[float(x), float(y)] for x, y in polygon],
        "holes": [[[float(x), float(y)] for x, y in h] for h in (holes or [])],
        "suggested_role": "unknown",
    }


def _art(*regions, complexity="simple"):
    return {
        "width_px": _PX, "height_px": _PX,
        "palette": sorted({r["color"] for r in regions}),
        "complexity": complexity, "background_removed": True,
        "simplification_level": "recomendada", "regions": list(regions),
    }


def _ret(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def _circ(cx, cy, r, n=72):
    return [[cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)]
            for i in range(n)] + [[cx + r, cy]]


def _faixa(pts, largura):
    cima = [[x, y - largura / 2] for x, y in pts]
    baixo = [[x, y + largura / 2] for x, y in reversed(pts)]
    return cima + baixo + [cima[0]]


def _bar(cx, cy, w, h):
    return _ret(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


# mm -> px no espaco 400 (o build reescala; usamos dimensao alvo por teste)
def _mm2px(v, alvo_mm):
    return v / alvo_mm * _PX


def _sample(test_id, label, grupo, stitch_type, w_mm, h_mm, art, *, notes=""):
    return {
        "test_id": test_id, "label": label, "group": grupo,
        "stitch_type": stitch_type, "width_mm": w_mm, "height_mm": h_mm,
        "artwork": art, "observe": notes,
    }


def _linha_mm(pts_mm, largura_mm, alvo_w, alvo_h):
    sx = _PX / alvo_w
    sy = _PX / alvo_h
    pts = [[x * sx, y * sy] for x, y in pts_mm]
    return _faixa(pts, largura_mm * (sx + sy) / 2)


def _bar_mm(cx, cy, w, h, alvo_w, alvo_h):
    sx = _PX / alvo_w
    sy = _PX / alvo_h
    return _bar(cx * sx, cy * sy, w * sx, h * sy)


# ---------------------------------------------------------------------------
# Kit v1
# ---------------------------------------------------------------------------
def kit_v1_samples() -> list[dict]:
    S: list[dict] = []
    m = 6.0  # margem mm

    # ---- TESTE A — RUNNING ----
    W = H = 60.0
    S.append(_sample("A1", "Reta 50 mm", "A-running", "running", W, H,
                     _art(_region(1, _linha_mm([[m, H / 2], [m + 48, H / 2]], 1.0, W, H))),
                     notes="definicao, microstitches"))
    S.append(_sample("A2", "Circulo", "A-running", "running", W, H,
                     _art(_region(1, _faixa(
                         [[W / 2 + 22 * math.cos(t / 20), H / 2 + 22 * math.sin(t / 20)]
                          for t in range(0, 127)], 1.0 * _PX / W)))),
                     )
    S.append(_sample("A3", "Curva S", "A-running", "running", W, H,
                     _art(_region(1, _linha_mm(
                         [[m + i, H / 2 + 16 * math.sin(i / 8)] for i in range(0, 49, 3)],
                         1.0, W, H)))))
    S.append(_sample("A4", "Canto 90", "A-running", "running", W, H,
                     _art(_region(1, _linha_mm(
                         [[m, m], [m, H - m], [W - m, H - m]], 1.0, W, H)))))
    S.append(_sample("A5", "Zigzag geometrico", "A-running", "running", W, H,
                     _art(_region(1, _linha_mm(
                         [[m + i * 6, H / 2 + (12 if i % 2 else -12)] for i in range(0, 8)],
                         1.0, W, H)))))

    # ---- TESTE B — SATIN ----
    W, H = 70.0, 60.0
    for tid, lbl, larg in (("B1", "Satin muito fina", 1.2), ("B2", "Satin fina", 2.0),
                           ("B3", "Satin media", 4.0), ("B4", "Satin larga", 6.0),
                           ("B5", "Satin proxima ao limite", 8.0)):
        S.append(_sample(tid, lbl, "B-satin", "satin", W, H,
                         _art(_region(1, _bar_mm(W / 2, H / 2, 45, larg, W, H))),
                         notes="cobertura, largura final, gaps, pull"))
    S.append(_sample("B6", "Satin curva", "B-satin", "satin", W, H,
                     _art(_region(1, _faixa(
                         [[W / 2 + 20 * math.cos(t / 18), H / 2 + 20 * math.sin(t / 18)]
                          for t in range(0, 60)], 4.0 * _PX / W)))))
    S.append(_sample("B7", "Satin taper", "B-satin", "satin", W, H,
                     _art(_region(1, [
                         [c * _PX / W for c in p] for p in
                         [[12, 28], [58, 25], [58, 35], [12, 32], [12, 28]]]))))
    S.append(_sample("B8", "Letra I", "B-satin", "satin", W, H,
                     _art(_region(1, _bar_mm(W / 2, H / 2, 5, 46, W, H)))))
    S.append(_sample("B9", "Canto moderado (L)", "B-satin", "satin", W, H,
                     _art(_region(1, [
                         [c * _PX / W for c in p] for p in
                         [[14, 12], [22, 12], [22, 40], [50, 40], [50, 48], [14, 48], [14, 12]]]))))

    # ---- TESTE C — FILL ----
    W = H = 60.0
    for tid, lbl in (("C1", "Quadrado fill 1"), ("C2", "Quadrado fill 2"),
                     ("C3", "Quadrado fill 3")):
        S.append(_sample(tid, lbl, "C-fill", "fill", W, H,
                         _art(_region(1, _bar_mm(W / 2, H / 2, 40, 40, W, H))),
                         notes="cobertura, rigidez, linhas aparentes, gaps"))
    S.append(_sample("C4", "Circulo fill", "C-fill", "fill", W, H,
                     _art(_region(1, _circ(_PX / 2, _PX / 2, _PX * 40 / (2 * W))))))
    S.append(_sample("C5", "Concava (L)", "C-fill", "fill", W, H,
                     _art(_region(1, [
                         [c * _PX / W for c in p] for p in
                         [[10, 10], [50, 10], [50, 28], [28, 28], [28, 50], [10, 50], [10, 10]]]))))
    S.append(_sample("C6", "Fill com hole", "C-fill", "fill", W, H,
                     _art(_region(1, _bar_mm(W / 2, H / 2, 42, 42, W, H),
                                  holes=[_circ(_PX / 2, _PX / 2, _PX * 8 / W)]))))

    # ---- TESTE D — PULL COMPENSATION (mesma geometria, presets diferem por tecido) ----
    W, H = 60.0, 40.0
    for tid, lbl in (("D1", "Pull satin - amostra"), ("D2", "Pull satin - repeticao"),
                     ("D3", "Pull fill - amostra")):
        st = "fill" if tid == "D3" else "satin"
        geo = (_bar_mm(W / 2, H / 2, 40, 30, W, H) if st == "fill"
               else _bar_mm(W / 2, H / 2, 42, 5, W, H))
        S.append(_sample(tid, lbl, "D-compensation", st, W, H,
                         _art(_region(1, geo)),
                         notes="MEDIR largura/altura fisica vs planejada"))

    # ---- TESTE E — UNDERLAY SATIN ----
    W, H = 60.0, 40.0
    for tid, lbl in (("E1", "Satin sem underlay ref"), ("E2", "Satin underlay ref 2"),
                     ("E3", "Satin underlay ref 3"), ("E4", "Satin underlay ref 4"),
                     ("E5", "Satin underlay combinado ref")):
        S.append(_sample(tid, lbl, "E-underlay-satin", "satin", W, H,
                         _art(_region(1, _bar_mm(W / 2, H / 2, 42, 4.5, W, H))),
                         notes="estabilidade/cobertura por estrategia de underlay do preset"))

    # ---- TESTE F — UNDERLAY FILL ----
    W = H = 50.0
    for tid, lbl in (("F1", "Fill underlay ref 1"), ("F2", "Fill underlay ref 2"),
                     ("F3", "Fill underlay ref 3")):
        S.append(_sample(tid, lbl, "F-underlay-fill", "fill", W, H,
                         _art(_region(1, _bar_mm(W / 2, H / 2, 36, 36, W, H))),
                         notes="rigidez/cobertura conforme underlay do preset"))

    # ---- TESTE G — TEXTO (traços simples, tamanhos progressivos) ----
    W, H = 90.0, 60.0
    for tid, lbl, alt in (("G1", "Texto 6 mm", 6.0), ("G2", "Texto 10 mm", 10.0),
                          ("G3", "Texto 16 mm", 16.0)):
        # "I H" com barras finas — proxy de texto sem fonte artistica
        regs = []
        x = m
        for k in range(4):
            regs.append(_region(k + 1, _bar_mm(x + 2, H / 2, 2.2, alt, W, H)))
            x += 8
        regs.append(_region(9, _bar_mm(m + 10, H / 2, 12, 2.0, W, H)))
        S.append(_sample(tid, lbl, "G-texto", "satin", W, H, _art(*regs),
                         notes="limite pratico de detalhe / min feature"))

    # ---- TESTE H — DETALHES ----
    W = H = 50.0
    def _dot(cx, cy, d):
        return _circ(cx * _PX / W, cy * _PX / H, d / 2 * _PX / W)
    for tid, lbl, d in (("H1", "Ponto 1.0 mm", 1.0), ("H2", "Ponto 1.5 mm", 1.5),
                        ("H3", "Ponto 2.5 mm", 2.5)):
        S.append(_sample(tid, lbl, "H-detalhe", "fill", W, H,
                         _art(_region(1, _dot(W / 2, H / 2, d))),
                         notes="calibrar min_feature_mm"))
    S.append(_sample("H4", "Linha fina 0.8 mm", "H-detalhe", "running", W, H,
                     _art(_region(1, _linha_mm([[m, H / 2], [W - m, H / 2]], 0.8, W, H)))))
    S.append(_sample("H5", "Triangulo pequeno", "H-detalhe", "fill", W, H,
                     _art(_region(1, [[c * _PX / W for c in p] for p in
                                      [[20, 30], [30, 30], [25, 20], [20, 30]]]))))
    S.append(_sample("H6", "Buraco pequeno", "H-detalhe", "fill", W, H,
                     _art(_region(1, _bar_mm(W / 2, H / 2, 30, 30, W, H),
                                  holes=[_dot(W / 2, H / 2, 2.5)]))))

    # ---- TESTE I — ARTE REAL COMBINADA (running + fill + satin) ----
    W, H = 90.0, 90.0
    S.append(_sample("I1", "Nome + flor (combo)", "I-arte-real", "combo", W, H, _art(
        _region(1, _circ(_PX * 0.35, _PX * 0.35, _PX * 0.16), color="#c0504d"),
        _region(2, _bar_mm(W / 2, H * 0.75, 60, 5, W, H), color="#4f6228"),
        _region(3, _linha_mm([[10, 82], [80, 82]], 1.0, W, H), color="#1f3864"),
        complexity="medium"), notes="combinacao dos algoritmos"))
    S.append(_sample("I2", "Logo simples (combo)", "I-arte-real", "combo", W, H, _art(
        _region(1, _bar_mm(W / 2, H / 2, 55, 40, W, H),
                holes=[_circ(_PX / 2, _PX / 2, _PX * 10 / W)], color="#365f91"),
        _region(2, _bar_mm(W / 2, H / 2, 6, 44, W, H), color="#c0504d"),
        complexity="medium"), notes="fill + satin + hole"))
    S.append(_sample("I3", "3 cores (combo)", "I-arte-real", "combo", W, H, _art(
        _region(1, _circ(_PX * 0.32, _PX * 0.5, _PX * 0.18), color="#c0504d"),
        _region(2, _circ(_PX * 0.55, _PX * 0.5, _PX * 0.18), color="#4f6228"),
        _region(3, _circ(_PX * 0.78, _PX * 0.5, _PX * 0.18), color="#1f3864"),
        complexity="medium"), notes="3 cores, sequenciamento"))

    return S
