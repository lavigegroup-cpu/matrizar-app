"""30 fixtures de regiao para o fill / tatami (Fase 6). Poligonos em mm."""
from __future__ import annotations

import math

from shapely.geometry import MultiPolygon, Polygon


def _circ(cx, cy, r, n=72):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _rect(w, h):
    return Polygon([(0, 0), (w, 0), (w, h), (0, h)])


def _estrela(cx, cy, R, r, pontas=5):
    pts = []
    for i in range(pontas * 2):
        ang = -math.pi / 2 + i * math.pi / pontas
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return Polygon(pts)


def _muitos_vertices(n=3000):
    return Polygon([(30 + 25 * math.cos(2 * math.pi * i / n), 30 + 25 * math.sin(2 * math.pi * i / n)) for i in range(n)])


FIXTURES: dict[str, Polygon | MultiPolygon] = {
    "01_quadrado": _rect(20, 20),
    "02_retangulo_largo": _rect(50, 12),
    "03_circulo": Polygon(_circ(20, 20, 18)),
    "04_oval": Polygon([(20 + 24 * math.cos(a), 15 + 12 * math.sin(a)) for a in [i * math.pi / 30 for i in range(60)]]),
    "05_triangulo": Polygon([(0, 0), (28, 0), (14, 24)]),
    "06_coracao": Polygon(
        [(0, 6)]
        + _circ(-6, 8, 8)[9:27]
        + _circ(6, 8, 8)[27:45]
        + [(0, -14)]
    ),
    "07_estrela": _estrela(20, 20, 20, 8),
    "08_L_concavo": Polygon([(0, 0), (30, 0), (30, 10), (10, 10), (10, 30), (0, 30)]),
    "09_U": Polygon([(0, 0), (30, 0), (30, 30), (22, 30), (22, 8), (8, 8), (8, 30), (0, 30)]),
    "10_C": Polygon([(0, 0), (30, 0), (30, 8), (8, 8), (8, 22), (30, 22), (30, 30), (0, 30)]),
    "11_donut": Polygon(_circ(20, 20, 18), [_circ(20, 20, 8)[::-1]]),
    "12_letra_O": Polygon([(0, 0), (24, 0), (24, 34), (0, 34)], [[(6, 8), (18, 8), (18, 26), (6, 26)][::-1]]),
    "13_letra_B": Polygon(
        [(0, 0), (18, 0), (18, 34), (0, 34)],
        [[(6, 5), (13, 5), (13, 15), (6, 15)][::-1], [(6, 19), (13, 19), (13, 30), (6, 30)][::-1]],
    ),
    "14_dois_holes": Polygon(
        [(0, 0), (40, 0), (40, 24), (0, 24)],
        [_circ(10, 12, 4)[::-1], _circ(28, 12, 5)[::-1]],
    ),
    "15_duas_ilhas": MultiPolygon([_rect(14, 20), Polygon([(24, 0), (40, 0), (40, 20), (24, 20)])]),
    "16_irregular": Polygon([(2, 10), (12, 2), (24, 8), (34, 4), (32, 20), (36, 30), (18, 26), (6, 32), (0, 20)]),
    "17_pequena": _rect(2.4, 2.4),
    "18_estreita": _rect(1.4, 24),
    "19_grande": _rect(70, 55),
    "20_muitos_vertices": _muitos_vertices(3000),
    "21_quadrado_a0": _rect(20, 20),
    "22_quadrado_a45": _rect(20, 20),
    "23_quadrado_a90": _rect(20, 20),
    "24_hole_a45": Polygon(_circ(20, 20, 18), [_circ(20, 20, 7)[::-1]]),
    "25_tres_segmentos": Polygon(
        [(0, 0), (40, 0), (40, 20), (0, 20)],
        [
            [(10, 4), (16, 4), (16, 16), (10, 16)][::-1],
            [(24, 4), (30, 4), (30, 16), (24, 16)][::-1],
        ],
    ),
    "26_quase_degenerada": Polygon([(0, 0), (30, 0), (30, 0.6), (0, 0.6)]),
    "27_multipolygon": MultiPolygon([Polygon(_circ(10, 10, 8)), Polygon(_circ(34, 10, 6))]),
    "28_ponta_aguda": Polygon([(0, 0), (40, 2), (0, 4), (6, 2)]),
    "29_borda_curva": Polygon([(0, 0), (30, 0)] + [(30 - i * 0.6, 4 + i) for i in range(20)] + [(0, 24)]),
    "30_alongada": _rect(90, 5),
}

# angulo por fixture (default 0)
ANGLES = {"22_quadrado_a45": 45.0, "23_quadrado_a90": 90.0, "24_hole_a45": 45.0}
