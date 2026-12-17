import math

import pytest

from embroidery.running.geometry import (
    comprimentos_acumulados,
    finito,
    interpolar,
    limpar_caminho,
    reverter,
    rotacionar_anel,
)

EPS = 0.05


def test_finito():
    assert finito([[0, 0], [1, 1]])
    assert not finito([[0, 0], [float("nan"), 1]])
    assert not finito([[0, 0], [float("inf"), 1]])


def test_limpar_remove_duplicados():
    p = limpar_caminho([[0, 0], [0, 0], [5, 0], [5, 0], [10, 0]], EPS)
    assert p == [[0, 0], [5, 0], [10, 0]]


def test_limpar_remove_segmento_quase_zero_colinear():
    p = limpar_caminho([[0, 0], [1e-4, 0], [10, 0]], EPS)
    assert p == [[0, 0], [10, 0]]


def test_limpar_preserva_canto():
    # segmento de aproximacao minusculo mas seguido de canto de 90 graus -> nao remove
    p = limpar_caminho([[0, 0], [10, 0], [10, 0.03], [20, 0.03]], EPS)
    assert any(abs(x - 10) < 1e-6 and abs(y - 0.03) < 1e-6 for x, y in p)


def test_comprimentos_acumulados():
    acc = comprimentos_acumulados([[0, 0], [3, 0], [3, 4]])
    assert acc == [0.0, 3.0, 7.0]


def test_interpolar_por_arco():
    pts = [[0, 0], [10, 0]]
    acc = comprimentos_acumulados(pts)
    assert interpolar(pts, acc, 0) == [0, 0]
    assert interpolar(pts, acc, 5)[0] == pytest.approx(5.0)
    assert interpolar(pts, acc, 10) == [10, 0]
    assert interpolar(pts, acc, 999) == [10, 0]  # clampa


def test_interpolar_atravessa_vertices():
    pts = [[0, 0], [10, 0], [10, 10]]
    acc = comprimentos_acumulados(pts)
    p = interpolar(pts, acc, 15)  # 10 no primeiro seg + 5 no segundo
    assert p[0] == pytest.approx(10.0)
    assert p[1] == pytest.approx(5.0)


def test_reverter():
    assert reverter([[0, 0], [1, 0], [2, 0]]) == [[2, 0], [1, 0], [0, 0]]


def test_rotacionar_anel():
    anel = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    r = rotacionar_anel(anel, 2)
    assert r[0] == [10, 10]
    assert r[0] == r[-1]  # continua fechado
    assert len(r) == len(anel)
