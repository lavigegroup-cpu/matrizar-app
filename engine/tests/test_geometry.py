import math

import pytest

from embroidery.geometry import (
    StitchPoint,
    construir_poligono,
    contorno_complexidade,
    dict_para_polygon,
    limpar_anel,
    metricas,
    polygon_para_dict,
    polyline_comprimento,
)

QUAD = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]


def test_stitchpoint():
    a, b = StitchPoint(0, 0), StitchPoint(3, 4)
    assert a.distance_to(b) == pytest.approx(5.0)
    assert b.to_dict() == {"x_mm": 3.0, "y_mm": 4.0}


def test_limpar_anel_fecha_e_remove_duplicados():
    r = limpar_anel([[0, 0], [0, 0], [1, 0], [1, 1]])
    assert r[0] == r[-1]
    assert len(r) == 4


def test_poligono_valido():
    g = construir_poligono(QUAD)
    assert g.valida and not g.reparada
    assert g.poligono.area == pytest.approx(100.0)


def test_poligono_com_buraco():
    g = construir_poligono(
        [[0, 0], [20, 0], [20, 20], [0, 20], [0, 0]],
        [[[5, 5], [15, 5], [15, 15], [5, 15], [5, 5]]],
    )
    assert g.valida
    assert g.poligono.area == pytest.approx(400 - 100)
    assert len(g.poligono.interiors) == 1


def test_poligono_auto_intersectante_e_reparado():
    # ampulheta (bowtie) -> invalido, deve reparar sem area zero
    g = construir_poligono([[0, 0], [10, 10], [10, 0], [0, 10], [0, 0]])
    assert g.valida
    assert g.reparada
    assert g.poligono.area > 0


def test_poligono_degenerado_falha_controlada():
    g = construir_poligono([[0, 0], [1, 1]])
    assert not g.valida
    assert g.poligono is None
    assert g.motivo


def test_nan_rejeitado():
    g = construir_poligono([[0, 0], [float("nan"), 1], [2, 2], [0, 0]])
    assert not g.valida


def test_metricas_quadrado():
    g = construir_poligono(QUAD).poligono
    m = metricas(g)
    assert m["area_mm2"] == pytest.approx(100.0)
    assert m["perimeter_mm"] == pytest.approx(40.0)
    assert m["aspect_ratio"] == pytest.approx(1.0)
    assert m["hole_count"] == 0


def test_complexidade_circulo_vs_recorte():
    assert contorno_complexidade(1000, 112) < contorno_complexidade(1000, 500)


def test_polygon_dict_roundtrip():
    g = construir_poligono(
        [[0, 0], [30, 0], [30, 30], [0, 30], [0, 0]],
        [[[10, 10], [20, 10], [20, 20], [10, 20], [10, 10]]],
    ).poligono
    d = polygon_para_dict(g)
    g2 = dict_para_polygon(d)
    assert g2.area == pytest.approx(g.area)
    assert len(g2.interiors) == 1


def test_polyline_comprimento():
    pts = [StitchPoint(0, 0), StitchPoint(0, 3), StitchPoint(4, 3)]
    assert polyline_comprimento(pts) == pytest.approx(7.0)
