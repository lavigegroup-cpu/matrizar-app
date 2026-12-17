import pytest
from shapely.geometry import Polygon

from embroidery.thickness import centerline, larguras


def _ret(w, h):
    return Polygon([[0, 0], [w, 0], [w, h], [0, h], [0, 0]])


def test_largura_de_retangulo():
    lw = larguras(_ret(5, 40))
    assert lw["max_width_mm"] == pytest.approx(5.0, abs=1.0)
    assert lw["median_width_mm"] is not None


def test_largura_none_para_geometria_minuscula():
    lw = larguras(Polygon([[0, 0], [0.2, 0], [0.2, 0.2], [0, 0.2]]))
    assert lw["max_width_mm"] is None or lw["max_width_mm"] < 1.0


def test_centerline_de_faixa_longa():
    c = centerline(_ret(4, 60))
    cl = c["centerline_mm"]
    assert cl is not None and len(cl) >= 2
    ys = [p[1] for p in cl]
    assert max(ys) - min(ys) > 30  # segue o comprimento
    xs = [p[0] for p in cl]
    assert max(xs) - min(xs) < 3  # fica no meio (largura ~4)
    assert c["branched"] is False


def test_centerline_none_para_forma_ramificada():
    # cruz -> esqueleto com bifurcacao -> centerline nao confiavel
    cruz = Polygon(
        [[8, 0], [12, 0], [12, 8], [20, 8], [20, 12], [12, 12], [12, 20],
         [8, 20], [8, 12], [0, 12], [0, 8], [8, 8], [8, 0]]
    )
    c = centerline(cruz)
    assert c["centerline_mm"] is None
