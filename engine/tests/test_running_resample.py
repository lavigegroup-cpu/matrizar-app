import pytest

from embroidery.running.curvature import curvatura_por_vertice, janela_suavizada
from embroidery.running.resample import reamostrar
from embroidery.running.types import RunningSettings


def _cfg(target, min_l=0.8, max_l=4.0):
    return RunningSettings(
        target_stitch_length_mm=target,
        min_stitch_length_mm=min_l,
        max_stitch_length_mm=max_l,
        curve_adaptation_enabled=True,
    )


def _run(pts, target, closed=False, must=None, **kw):
    k = janela_suavizada(curvatura_por_vertice(pts, closed=closed), 1)
    return reamostrar(pts, _cfg(target, **kw), k, must or [], closed)


def _xs(res):
    return [round(p[0], 4) for p in res["points"]]


def test_golden_10_2():
    assert _xs(_run([[0, 0], [10, 0]], 2.0)) == [0, 2, 4, 6, 8, 10]


def test_golden_10_3():
    xs = _xs(_run([[0, 0], [10, 0]], 3.0))
    assert xs[0] == 0 and xs[-1] == 10
    for i in range(len(xs) - 1):
        assert 0.8 <= xs[i + 1] - xs[i] <= 4.0


def test_golden_11_2_5():
    xs = _xs(_run([[0, 0], [11, 0]], 2.5))
    assert xs[0] == 0 and xs[-1] == 11
    assert all(0.8 <= xs[i + 1] - xs[i] <= 4.0 for i in range(len(xs) - 1))


def test_linha_muito_curta_2_pontos():
    res = _run([[0, 0], [0.5, 0]], 2.0)
    assert len(res["points"]) == 2


def test_linha_100mm():
    res = _run([[0, 0], [100, 0]], 2.2)
    n = len(res["points"])
    assert 40 <= n <= 55
    xs = _xs(res)
    assert xs[0] == 0 and xs[-1] == 100


def test_respeita_max_length():
    # target grande, mas max limita
    res = _run([[0, 0], [50, 0]], 20.0, max_l=5.0)
    xs = _xs(res)
    assert all(xs[i + 1] - xs[i] <= 5.0 + 1e-6 for i in range(len(xs) - 1))


def test_canto_obrigatorio_e_respeitado():
    pts = [[0, 0], [10, 0], [10, 10]]
    # comprimento do canto = 10 (arc length ate o vertice [10,0])
    res = _run(pts, 3.0, must=[10.0])
    tem_canto = any(abs(p[0] - 10) < 1e-6 and abs(p[1]) < 1e-6 for p in res["points"])
    assert tem_canto


def test_nunca_gera_segmento_zero():
    res = _run([[0, 0], [7, 0]], 2.0)
    xs = _xs(res)
    assert all(xs[i + 1] - xs[i] > 1e-6 for i in range(len(xs) - 1))
