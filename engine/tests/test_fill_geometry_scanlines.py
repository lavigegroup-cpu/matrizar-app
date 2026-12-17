import math

import pytest
from shapely.geometry import LineString, Point, Polygon

from embroidery.fill.clipping import segmentos_da_linha
from embroidery.fill.geometry import (
    principal_axis_angle,
    rotacionar_ponto,
    segmento_dentro,
)
from embroidery.fill.scanlines import estimar_pontos, linhas_y
from embroidery.fill.spacing import (
    density_to_row_spacing,
    nivel_para_row_spacing,
    row_spacing_to_density,
)
from embroidery.fill.stitches import distribuir


def test_linhas_y_cobre_e_espaca():
    ys = linhas_y(0.0, 10.0, 2.0)
    assert len(ys) == 5
    assert all(abs((ys[i + 1] - ys[i]) - 2.0) < 1e-9 for i in range(len(ys) - 1))
    assert 0 < ys[0] < 2 and 8 < ys[-1] < 10


def test_linhas_y_spacing_invalido():
    with pytest.raises(ValueError):
        linhas_y(0, 10, 0)


def test_estimar_pontos():
    assert estimar_pontos(100.0, 2.0, 5.0) == 10


def test_density_to_row_spacing_identidade_com_clamp():
    assert density_to_row_spacing(0.42) == pytest.approx(0.42)
    assert density_to_row_spacing(0.05) >= 0.25
    assert density_to_row_spacing(5.0) <= 1.2
    assert row_spacing_to_density(0.42) == pytest.approx(0.42)
    assert nivel_para_row_spacing("cheio") < nivel_para_row_spacing("leve")


def test_clipping_sem_hole():
    poly = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    segs = segmentos_da_linha(poly, 5.0, 0, 10, 0.5)
    assert len(segs) == 1
    assert segs[0][0] == pytest.approx(0.0) and segs[0][1] == pytest.approx(10.0)


def test_clipping_com_hole_gera_dois_segmentos():
    poly = Polygon([(0, 0), (20, 0), (20, 20), (0, 20)], [[(8, 8), (12, 8), (12, 12), (8, 12)]])
    segs = segmentos_da_linha(poly, 10.0, 0, 20, 0.5)
    assert len(segs) == 2
    assert segs[0][1] <= 8.01
    assert segs[1][0] >= 11.99


def test_clipping_tres_segmentos():
    poly = Polygon(
        [(0, 0), (40, 0), (40, 20), (0, 20)],
        [[(10, 5), (15, 5), (15, 15), (10, 15)], [(24, 5), (30, 5), (30, 15), (24, 15)]],
    )
    segs = segmentos_da_linha(poly, 10.0, 0, 40, 0.5)
    assert len(segs) == 3


def test_rotacao_inversa_recupera_ponto():
    ox, oy = 5.0, 7.0
    x, y = 12.3, -4.1
    rx, ry = rotacionar_ponto(x, y, 37.0, ox, oy)
    bx, by = rotacionar_ponto(rx, ry, -37.0, ox, oy)
    assert bx == pytest.approx(x, abs=1e-9)
    assert by == pytest.approx(y, abs=1e-9)


def test_segmento_dentro():
    poly = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert segmento_dentro((1, 1), (9, 9), poly, 0.05)
    assert not segmento_dentro((1, 1), (20, 1), poly, 0.05)


def test_principal_axis_de_retangulo_alongado():
    ang = principal_axis_angle(Polygon([(0, 0), (40, 0), (40, 4), (0, 4)]))
    assert ang < 10 or ang > 170  # eixo dominante ~ horizontal


def test_distribuir_uniforme_e_sem_microstitch():
    pts = distribuir(0.0, 10.0, 3.0, target_len=2.0, min_len=0.8, max_len=4.0)
    xs = [p[0] for p in pts]
    assert xs[0] == 0.0 and xs[-1] == 10.0
    for i in range(len(xs) - 1):
        assert 0.8 <= xs[i + 1] - xs[i] <= 4.0


def test_distribuir_segmento_curto():
    pts = distribuir(0.0, 0.5, 3.0, 2.0, 0.8, 4.0)
    assert len(pts) == 2
