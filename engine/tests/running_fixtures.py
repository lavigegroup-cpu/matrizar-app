"""25 fixtures de caminho para o running stitch (Fase 5). Coordenadas em mm."""
from __future__ import annotations

import math


def _linha(x0, y0, x1, y1, n=2):
    return [[x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1)] for i in range(n)]


def _arco(cx, cy, r, a0, a1, n=40):
    return [
        [cx + r * math.cos(a0 + (a1 - a0) * i / (n - 1)), cy + r * math.sin(a0 + (a1 - a0) * i / (n - 1))]
        for i in range(n)
    ]


def _circulo(cx, cy, r, n=64):
    p = [[cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)] for i in range(n)]
    p.append(list(p[0]))
    return p


def _oval(cx, cy, rx, ry, n=64):
    p = [[cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)] for i in range(n)]
    p.append(list(p[0]))
    return p


def _poligono(pts):
    return pts + [list(pts[0])]


def _senoide(x0, x1, y0, amp, freq, n=120):
    return [
        [x0 + (x1 - x0) * i / (n - 1), y0 + amp * math.sin(freq * 2 * math.pi * i / (n - 1))]
        for i in range(n)
    ]


def _s_curve(n=80):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        pts.append([40 * t, 10 * math.sin(math.pi * t) + 20 * t])
    return pts


def _estrela_contorno(cx, cy, R, r, pontas=5):
    pts = []
    for i in range(pontas * 2):
        ang = -math.pi / 2 + i * math.pi / pontas
        rad = R if i % 2 == 0 else r
        pts.append([cx + rad * math.cos(ang), cy + rad * math.sin(ang)])
    pts.append(list(pts[0]))
    return pts


PATHS: dict[str, dict] = {
    "01_reta_10mm": {"path_mm": _linha(0, 0, 10, 0), "closed": False},
    "02_reta_longa_100mm": {"path_mm": _linha(0, 0, 100, 0), "closed": False},
    "03_reta_curta": {"path_mm": _linha(0, 0, 0.5, 0), "closed": False},
    "04_L_90": {"path_mm": [[0, 0], [10, 0], [10, 10]], "closed": False},
    "05_V_agudo": {"path_mm": [[0, 0], [10, 0], [0, 0.6]], "closed": False},
    "06_zigzag": {"path_mm": [[0, 0], [5, 6], [10, 0], [15, 6], [20, 0], [25, 6]], "closed": False},
    "07_arco_suave": {"path_mm": _arco(0, 0, 20, math.radians(200), math.radians(340)), "closed": False},
    "08_semicirculo": {"path_mm": _arco(0, 0, 15, 0, math.pi), "closed": False},
    "09_circulo_fechado": {"path_mm": _circulo(0, 0, 12), "closed": True},
    "10_oval_fechado": {"path_mm": _oval(0, 0, 18, 10), "closed": True},
    "11_quadrado_fechado": {"path_mm": _poligono([[0, 0], [20, 0], [20, 20], [0, 20]]), "closed": True},
    "12_triangulo": {"path_mm": _poligono([[0, 0], [20, 0], [10, 17]]), "closed": True},
    "13_estrela_contorno": {"path_mm": _estrela_contorno(0, 0, 20, 8), "closed": True},
    "14_onda_senoidal": {"path_mm": _senoide(0, 60, 0, 6, 3), "closed": False},
    "15_curva_S": {"path_mm": _s_curve(), "closed": False},
    "16_duplicados": {"path_mm": [[0, 0], [0, 0], [5, 0], [5, 0], [5, 0], [10, 0]], "closed": False},
    "17_segmento_zero": {"path_mm": [[0, 0], [1e-4, 0], [10, 0]], "closed": False},
    "18_reverse": {"path_mm": _arco(0, 0, 20, math.radians(200), math.radians(340)), "closed": False, "reverse": True},
    "19_loop_fechamento_minusculo": {
        "path_mm": _poligono([[0, 0], [20, 0], [20, 20], [0, 20]])[:-1] + [[0.02, 0]],
        "closed": True,
    },
    "20_curva_densa": {"path_mm": _senoide(0, 40, 0, 4, 8, n=300), "closed": False},
    "21_centerline_cursiva": {
        "path_mm": [[0, 10], [4, 4], [8, 12], [12, 3], [16, 11], [20, 5], [24, 10]],
        "closed": False,
    },
    "22_contorno_coracao": {
        "path_mm": _poligono(
            _arco(-6, 0, 7, math.radians(150), math.radians(-30))[:20]
            + _arco(6, 0, 7, math.radians(210), math.radians(30))[:20]
            + [[0, 18]]
        ),
        "closed": True,
    },
    "23_pequena_irregularidade": {
        "path_mm": [[0, 0], [10, 0.05], [20, -0.03], [30, 0.02], [40, 0]],
        "closed": False,
    },
    "24_quase_reta": {"path_mm": [[0, 0], [25, 0.2], [50, 0]], "closed": False},
    "25_invalido_nan": {"path_mm": [[0, 0], [float("nan"), 1], [10, 0]], "closed": False},
}
