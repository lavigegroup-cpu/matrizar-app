"""40 fixtures de coluna para o satin (Fase 7). Poligono + centerline em mm."""
from __future__ import annotations

import math

from shapely.geometry import LineString, Polygon


def _norm(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    return (-dy / n, dx / n)


def _ribbon(cl, width_fn):
    """Poligono a partir da centerline offsetada +-w(t)/2 (largura variavel)."""
    n = len(cl)
    esq, dir_ = [], []
    for i, c in enumerate(cl):
        t = i / (n - 1)
        w = max(0.05, width_fn(t))
        a = cl[max(0, i - 1)]
        b = cl[min(n - 1, i + 1)]
        nx, ny = _norm(a, b)
        esq.append((c[0] + nx * w / 2, c[1] + ny * w / 2))
        dir_.append((c[0] - nx * w / 2, c[1] - ny * w / 2))
    poly = Polygon(esq + dir_[::-1])
    return poly if poly.is_valid else poly.buffer(0)


def _reta(x0, y0, x1, y1, n=30):
    return [[x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1)] for i in range(n)]


def _arco(cx, cy, r, a0, a1, n=40):
    return [[cx + r * math.cos(a0 + (a1 - a0) * i / (n - 1)), cy + r * math.sin(a0 + (a1 - a0) * i / (n - 1))] for i in range(n)]


def _sen(x0, x1, amp, freq, n=60):
    return [[x0 + (x1 - x0) * i / (n - 1), amp * math.sin(freq * math.pi * i / (n - 1))] for i in range(n)]


def _const(w):
    return lambda t: w


def _fix(cl, wfn, note=""):
    return {"polygon": _ribbon(cl, wfn), "centerline_mm": [list(p) for p in cl], "note": note}


FIXTURES: dict[str, dict] = {
    "01_reta_estreita": _fix(_reta(0, 0, 22, 0), _const(3.5)),
    "02_coluna_vertical": _fix(_reta(0, 0, 0, 25), _const(3.0)),
    "03_coluna_horizontal": _fix(_reta(0, 0, 25, 0), _const(3.0)),
    "04_coluna_diagonal": _fix(_reta(0, 0, 18, 18), _const(3.0)),
    "05_curva_suave": _fix(_arco(0, 0, 20, math.radians(200), math.radians(320)), _const(3.0)),
    "06_arco": _fix(_arco(0, 0, 16, 0, math.pi), _const(2.8)),
    "07_S": _fix(_sen(0, 34, 7, 1), _const(3.2)),
    "08_C_estreito": _fix(_arco(0, 0, 14, math.radians(60), math.radians(300)), _const(2.6)),
    "09_U_estreito": _fix([[0, 20], [0, 4], [4, 0], [16, 0], [20, 4], [20, 20]], _const(2.8)),
    "10_L_arredondado": _fix([[0, 0], [14, 0], [18, 2], [20, 6], [20, 20]], _const(3.0)),
    "11_onda": _fix(_sen(0, 40, 5, 3), _const(3.0)),
    "12_largura_crescente": _fix(_reta(0, 0, 24, 0), lambda t: 1.5 + 4.0 * t),
    "13_largura_decrescente": _fix(_reta(0, 0, 24, 0), lambda t: 5.5 - 4.0 * t),
    "14_taper_duas_pontas": _fix(_reta(0, 0, 26, 0), lambda t: 0.15 + 4.5 * math.sin(math.pi * t)),
    "15_folha": _fix(_arco(0, 0, 18, math.radians(210), math.radians(330)), lambda t: 0.2 + 5.0 * math.sin(math.pi * t)),
    "16_gota": _fix(_reta(0, 0, 20, 0), lambda t: 0.2 + 6.0 * (1 - t) ** 0.7),
    "17_petala": _fix(_sen(0, 22, 3, 1), lambda t: 0.3 + 5.0 * math.sin(math.pi * t)),
    "18_muito_estreita": _fix(_reta(0, 0, 20, 0), _const(0.6)),
    "19_muito_larga": _fix(_reta(0, 0, 16, 0), _const(12.0)),
    "20_split_threshold": _fix(_reta(0, 0, 18, 0), _const(6.5)),
    "21_acima_hard_max": _fix(_reta(0, 0, 16, 0), _const(10.5)),
    "22_curva_interna_forte": _fix(_arco(0, 0, 6, math.radians(200), math.radians(340)), _const(3.0)),
    "23_canto_moderado": _fix([[0, 0], [12, 0], [12, 12]], _const(3.0)),
    "24_canto_agudo": _fix([[0, 0], [14, 0], [1, 3]], _const(3.0)),
    "25_centerline_duplicados": {
        "polygon": _ribbon(_reta(0, 0, 20, 0), _const(3.0)),
        "centerline_mm": [[0, 0], [0, 0], [10, 0], [10, 0], [20, 0]],
        "note": "duplicados",
    },
    "26_centerline_zero_seg": {
        "polygon": _ribbon(_reta(0, 0, 20, 0), _const(3.0)),
        "centerline_mm": [[0, 0], [1e-4, 0], [20, 0]],
        "note": "segmento zero",
    },
    "27_reverse": _fix(_arco(0, 0, 20, math.radians(200), math.radians(320)), _const(3.0), "reverse"),
    "28_left_first": _fix(_reta(0, 0, 20, 0), _const(3.0), "left_first"),
    "29_right_first": _fix(_reta(0, 0, 20, 0), _const(3.0), "right_first"),
    "30_hole_ambiguo": {
        "polygon": Polygon(
            [(-2, -3), (24, -3), (24, 3), (-2, 3)], [[(8, -1.2), (14, -1.2), (14, 1.2), (8, 1.2)]]
        ),
        "centerline_mm": _reta(0, 0, 22, 0),
        "note": "hole",
    },
    "31_branch": {
        "polygon": _ribbon(_reta(0, 0, 20, 0), _const(3.0)),
        "centerline_mm": _reta(0, 0, 20, 0),
        "branched": True,
        "note": "branch",
    },
    "32_curva_longa": _fix(_arco(0, 0, 40, math.radians(180), math.radians(360), n=80), _const(3.0)),
    "33_coluna_curta": _fix(_reta(0, 0, 4, 0, n=6), _const(2.5)),
    "34_irregular_estreita": _fix(
        [[0, 0], [6, 1], [11, -1], [16, 2], [22, 0], [28, 1]], _const(2.8)
    ),
    "35_largura_variando_rapido": _fix(_reta(0, 0, 24, 0), lambda t: 2.0 + 3.0 * abs(math.sin(4 * math.pi * t))),
    "36_letra_I": _fix(_reta(0, 0, 0, 26), _const(3.4)),
    "37_letra_L": _fix([[0, 20], [0, 0], [16, 0]], _const(3.0)),
    "38_letra_C": _fix(_arco(0, 0, 13, math.radians(55), math.radians(305)), _const(2.8)),
    "39_traco_cursivo": _fix(_sen(0, 30, 4, 1.5), _const(2.4)),
    "40_haste_flor": _fix(_reta(0, 0, 0.5, 24), _const(2.2)),
}

MODES = {
    "27_reverse": {"reverse": True},
    "28_left_first": {"start_side": "left_first"},
    "29_right_first": {"start_side": "right_first"},
}
