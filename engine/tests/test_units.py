import pytest

from embroidery.units import CoordinateTransform


def test_pixel_para_mm_basico():
    ct = CoordinateTransform.from_physical_width(200, 100, 100.0)
    assert ct.width_mm == 100.0
    assert ct.height_mm == pytest.approx(50.0)
    assert ct.pixel_to_mm(200, 100) == pytest.approx((100.0, 50.0))
    assert ct.pixel_to_mm(0, 0) == (0.0, 0.0)


def test_roundtrip_pixel_mm():
    ct = CoordinateTransform.from_physical_width(640, 480, 128.0)
    for x, y in [(0, 0), (123, 456), (639, 479)]:
        mx, my = ct.pixel_to_mm(x, y)
        rx, ry = ct.mm_to_pixel(mx, my)
        assert rx == pytest.approx(x, abs=1e-6)
        assert ry == pytest.approx(y, abs=1e-6)


def test_escala_uniforme_preserva_proporcao():
    ct = CoordinateTransform.from_physical_width(300, 200, 90.0)
    assert ct.scale_x == pytest.approx(ct.scale_y)
    assert (ct.width_mm / ct.height_mm) == pytest.approx(300 / 200)


def test_from_physical_size_encaixa_mantendo_proporcao():
    # imagem 2:1 dentro de uma caixa 100x100 -> 100 x 50
    ct = CoordinateTransform.from_physical_size(400, 200, 100.0, 100.0)
    assert ct.width_mm == pytest.approx(100.0)
    assert ct.height_mm == pytest.approx(50.0)


def test_bbox_e_area():
    ct = CoordinateTransform.from_physical_width(100, 100, 50.0)
    assert ct.bbox_to_mm((10, 20, 30, 40)) == pytest.approx((5.0, 10.0, 15.0, 20.0))
    assert ct.area_px_to_mm2(4) == pytest.approx(1.0)  # (0.5mm)^2 por px


def test_dimensoes_invalidas():
    with pytest.raises(ValueError):
        CoordinateTransform.from_physical_width(0, 100, 50.0)
    with pytest.raises(ValueError):
        CoordinateTransform.from_physical_width(100, 100, 0.0)
    with pytest.raises(ValueError):
        CoordinateTransform.from_physical_size(100, 100, 10.0, -1.0)
