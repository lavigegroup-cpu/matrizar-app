import pytest
from shapely.geometry import Polygon

from embroidery.classify import (
    ROLE_POR_CLASSE,
    STRATEGY_POR_CLASSE,
    GeoClass,
    analisar_regiao,
)
from embroidery.presets import PresetResolver

PARAMS = PresetResolver().resolve("algodao", "logo", "automatico").to_dict()


def _ret(w, h, x=0, y=0):
    return Polygon([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]])


def test_linha_fina_e_line_candidate():
    a = analisar_regiao(_ret(1.0, 40), PARAMS)
    assert a["classification"] == GeoClass.LINE_CANDIDATE.value
    assert a["centerline_mm"]


def test_faixa_estreita_e_narrow_region():
    a = analisar_regiao(_ret(4.0, 40), PARAMS)
    assert a["classification"] == GeoClass.NARROW_REGION.value


def test_area_grande_e_filled_region():
    a = analisar_regiao(_ret(40, 40), PARAMS)
    assert a["classification"] == GeoClass.FILLED_REGION.value


def test_regiao_minuscula_e_too_small():
    a = analisar_regiao(_ret(0.5, 0.5), PARAMS)
    assert a["classification"] == GeoClass.TOO_SMALL.value


def test_maps_cobrem_todas_as_classes():
    for c in GeoClass:
        assert c in STRATEGY_POR_CLASSE
        assert c in ROLE_POR_CLASSE


def test_metricas_presentes():
    a = analisar_regiao(_ret(10, 20), PARAMS)
    for k in ("area_mm2", "perimeter_mm", "aspect_ratio", "compactness", "hole_count", "contour_complexity"):
        assert k in a
