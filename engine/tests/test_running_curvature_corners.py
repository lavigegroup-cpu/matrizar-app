import math

import pytest

from embroidery.running.corners import detectar_cantos, posicoes_obrigatorias
from embroidery.running.curvature import (
    curvatura_no_arco,
    curvatura_por_vertice,
    janela_suavizada,
    resumo,
)
from embroidery.running.geometry import comprimentos_acumulados


# ---- curvatura ---------------------------------------------------------
def test_curvatura_reta_e_zero():
    k = curvatura_por_vertice([[0, 0], [5, 0], [10, 0]], closed=False)
    assert max(k) == 0.0


def test_curvatura_canto_e_positiva():
    k = curvatura_por_vertice([[0, 0], [10, 0], [10, 10]], closed=False)
    assert k[1] > 0


def test_curvatura_circulo_aprox_constante():
    n = 48
    circ = [[math.cos(2 * math.pi * i / n) * 10, math.sin(2 * math.pi * i / n) * 10] for i in range(n)]
    circ.append(circ[0])
    k = curvatura_por_vertice(circ, closed=True)[:n]
    interno = k[2:-2]
    assert max(interno) - min(interno) < 0.05


def test_resumo():
    mx, avg = resumo([0.0, 0.2, 0.4])
    assert mx == 0.4
    assert avg == pytest.approx(0.2)


def test_curvatura_no_arco_interpola():
    pts = [[0, 0], [10, 0], [10, 10]]
    acc = comprimentos_acumulados(pts)
    k = curvatura_por_vertice(pts, closed=False)
    assert curvatura_no_arco(pts, acc, 10.0, k) == pytest.approx(k[1])


# ---- cantos -----------------------------------------------------------
def test_L_detecta_um_canto():
    cantos, agudos = detectar_cantos([[0, 0], [10, 0], [10, 10]], 35.0, 150.0)
    assert cantos == [1]
    assert agudos == []


def test_V_agudo_e_marcado():
    cantos, agudos = detectar_cantos([[0, 0], [10, 0], [0, 0.5]], 35.0, 150.0)
    assert 1 in cantos
    assert 1 in agudos


def test_reta_nao_tem_canto():
    cantos, _ = detectar_cantos([[0, 0], [5, 0.01], [10, 0]], 35.0, 150.0)
    assert cantos == []


def test_posicoes_obrigatorias():
    pts = [[0, 0], [10, 0], [10, 10]]
    pos = posicoes_obrigatorias(pts, [1])
    assert pos == [10.0]
