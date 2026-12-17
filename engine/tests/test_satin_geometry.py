import math

import pytest
from shapely.geometry import LineString, Polygon

from embroidery.satin.centerline import preparar_centerline, reamostrar_centerline
from embroidery.satin.geometry import (
    normal_de,
    raio_ate_borda,
    segmento_dentro,
    segmentos_cruzam,
    tangente_no_arco,
)
from embroidery.satin.pairing import construir_pares, curvaturas_centerline
from embroidery.satin.rails import detectar_rail_crossing, extrair_rails
from embroidery.satin.geometry import comprimentos_acumulados


def _ribbon(cl, w):
    return LineString(cl).buffer(w / 2.0, cap_style=2, join_style=2)


class _S:
    spacing_mm = 0.5
    min_spacing_mm = 0.2
    max_spacing_mm = 0.8
    curve_adaptation_enabled = True
    curve_gain = 0.9
    curve_spacing_factor = 0.55
    epsilon_mm = 0.05
    preferred_max_width_mm = 6.0


def test_normal_perpendicular_a_tangente():
    t = (1.0, 0.0)
    n = normal_de(t)
    assert abs(t[0] * n[0] + t[1] * n[1]) < 1e-9


def test_raio_ate_borda_mede_largura():
    poly = _ribbon([[0, 0], [20, 0]], 4.0)
    d, p, hole = raio_ate_borda((10.0, 0.0), (0.0, 1.0), poly, 50.0)
    assert d == pytest.approx(2.0, abs=0.05)
    assert hole is False


def test_segmento_dentro():
    poly = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert segmento_dentro((1, 1), (9, 9), poly, 0.05)
    assert not segmento_dentro((1, 1), (25, 1), poly, 0.05)


def test_segmentos_cruzam():
    assert segmentos_cruzam((0, 0), (10, 10), (0, 10), (10, 0))
    assert not segmentos_cruzam((0, 0), (10, 0), (0, 5), (10, 5))


def test_preparar_centerline_ok():
    poly = _ribbon([[0, 0], [20, 0]], 4.0)
    cl, motivo = preparar_centerline([[0, 0], [20, 0]], poly, 0.05)
    assert motivo is None and cl is not None


def test_preparar_centerline_fora_da_regiao():
    poly = _ribbon([[0, 0], [20, 0]], 4.0)
    cl, motivo = preparar_centerline([[0, 40], [20, 40]], poly, 0.05)
    assert motivo == "SATIN_CENTERLINE_INVALID"


def test_rails_paralelos_em_coluna_reta():
    cl = [[i, 0] for i in range(0, 21)]
    poly = _ribbon(cl, 4.0)
    k = curvaturas_centerline(cl)
    pos = reamostrar_centerline(cl, _S(), k)
    pares, w = construir_pares(cl, pos, poly, _S())
    assert len(pares) >= 10
    for p in pares:
        assert p.width_mm == pytest.approx(4.0, abs=0.3)
        # left acima, right abaixo (y) — consistente
        assert p.left[1] > p.center[1] - 1e-6
        assert p.right[1] < p.center[1] + 1e-6
    assert detectar_rail_crossing(pares) == 0


def test_rails_nao_trocam_de_lado_em_curva():
    cl = [[15 * math.cos(math.radians(a)), 15 * math.sin(math.radians(a))] for a in range(200, 341, 4)]
    poly = _ribbon(cl, 3.0)
    k = curvaturas_centerline(cl)
    pos = reamostrar_centerline(cl, _S(), k)
    pares, w = construir_pares(cl, pos, poly, _S())
    # o rail esquerdo deve variar suavemente (sem saltos = troca de lado)
    saltos = 0
    for i in range(len(pares) - 1):
        d = math.hypot(pares[i].left[0] - pares[i + 1].left[0], pares[i].left[1] - pares[i + 1].left[1])
        if d > 4.0:  # muito maior que o spacing -> provavel troca de lado
            saltos += 1
    assert saltos == 0


def test_reamostrar_adapta_em_curva():
    reto = [[i, 0] for i in range(0, 21)]
    curvo = [[10 * math.cos(t / 5), 10 * math.sin(t / 5)] for t in range(0, 30)]
    kr = curvaturas_centerline(reto)
    kc = curvaturas_centerline(curvo)
    pr = reamostrar_centerline(reto, _S(), kr)
    pc = reamostrar_centerline(curvo, _S(), kc)
    # densidade de amostras por mm maior na curva
    from embroidery.satin.geometry import comprimentos_acumulados as ca
    dr = len(pr) / ca(reto)[-1]
    dc = len(pc) / ca(curvo)[-1]
    assert dc > dr
