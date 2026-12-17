"""Goldens de proporcao (item 8). Regra do produto: preservar a proporcao da arte."""
import math

import pytest

from embroidery.size_model import SizeModel
from embroidery.build import build_pattern
from tests.geo_artworks import _art, _region, _ret, _circulo

EPS = 1e-4


def _resolve(canvas, bbox, **kw):
    return SizeModel.resolve(canvas_px=canvas, artwork_bbox_px=bbox, **kw)


# ---------------------------------------------------------------- unit: SizeModel

def test_1_1_largura_100_gera_altura_100():
    sm = _resolve((400, 400), (300, 300), requested_width_mm=100.0)
    assert sm.effective_width_mm == pytest.approx(100.0, abs=EPS)
    assert sm.effective_height_mm == pytest.approx(100.0, abs=EPS)
    assert abs(sm.scale_x_mm_per_px - sm.scale_y_mm_per_px) <= EPS
    assert sm.preserve_aspect_ratio is True
    assert sm.distorted is False
    assert sm.aspect_ratio_source == "artwork_bbox"


def test_2_1_largura_100_gera_altura_50():
    sm = _resolve((800, 400), (600, 300), requested_width_mm=100.0)
    assert sm.effective_width_mm == pytest.approx(100.0, abs=EPS)
    assert sm.effective_height_mm == pytest.approx(50.0, abs=EPS)
    assert abs(sm.scale_x_mm_per_px - sm.scale_y_mm_per_px) <= EPS


def test_1_2_altura_100_gera_largura_50():
    sm = _resolve((400, 800), (300, 600), requested_height_mm=100.0)
    assert sm.effective_height_mm == pytest.approx(100.0, abs=EPS)
    assert sm.effective_width_mm == pytest.approx(50.0, abs=EPS)
    assert abs(sm.scale_x_mm_per_px - sm.scale_y_mm_per_px) <= EPS


def test_altura_inconsistente_e_recalculada_da_largura():
    # arte 1:1, pede 100 x 73 -> altura ignorada, vira 100, com aviso
    sm = _resolve((400, 400), (400, 400), requested_width_mm=100.0, requested_height_mm=73.0)
    assert sm.effective_height_mm == pytest.approx(100.0, abs=EPS)
    assert "SIZE_HEIGHT_RECOMPUTED_FROM_WIDTH" in sm.warnings
    assert sm.distorted is False


def test_desbloqueio_explicito_permite_distorcao_com_aviso():
    sm = _resolve(
        (400, 400), (400, 400),
        requested_width_mm=100.0, requested_height_mm=73.0,
        preserve_aspect_ratio=False,
    )
    assert sm.distorted is True
    assert "SIZE_ASPECT_RATIO_OVERRIDDEN" in sm.warnings
    assert sm.effective_width_mm == pytest.approx(100.0, abs=EPS)
    assert sm.effective_height_mm == pytest.approx(73.0, abs=EPS)


def test_bbox_pequena_no_canvas_grande_usa_bbox_nao_canvas():
    # canvas 1000x1000 (1:1) mas arte visivel 2:1 -> width 100 -> height 50
    sm = _resolve((1000, 1000), (200, 100), requested_width_mm=100.0)
    assert sm.aspect_ratio_source == "artwork_bbox"
    assert sm.effective_height_mm == pytest.approx(50.0, abs=EPS)
    assert sm.artwork_bbox_aspect_ratio == pytest.approx(2.0, abs=1e-3)
    assert sm.source_canvas_aspect_ratio == pytest.approx(1.0, abs=1e-3)


def test_sem_dimensao_erro():
    with pytest.raises(ValueError):
        _resolve((400, 400), (400, 400))


# --------------------------------------------------------- integracao: build_pattern

def test_build_1_1_preserva_proporcao():
    art = _art(_region(1, _ret(60, 60, 340, 340)))  # bbox ~ 280x280 (1:1)
    out = build_pattern(art, 100.0, fabric="algodao", style="automatico")
    p = out["pattern"]
    assert p["width_mm"] == pytest.approx(100.0, abs=1e-3)
    assert p["height_mm"] == pytest.approx(100.0, abs=1e-3)
    sm = out["metrics"]["size_model"]
    assert sm["aspect_scale_delta"] <= 1e-4
    assert sm["preserve_aspect_ratio"] is True


def test_build_2_1_preserva_proporcao():
    art = _art(_region(1, _ret(40, 120, 360, 280)))  # bbox 320x160 (2:1)
    out = build_pattern(art, 100.0, fabric="algodao", style="automatico")
    p = out["pattern"]
    assert p["width_mm"] == pytest.approx(100.0, abs=1e-3)
    assert p["height_mm"] == pytest.approx(50.0, abs=1.0)
    assert out["metrics"]["size_model"]["aspect_scale_delta"] <= 1e-4


def test_build_circulo_1_1_nao_deforma():
    art = _art(_region(1, _circulo(200, 200, 150)))
    out = build_pattern(art, 100.0, 73.0, fabric="algodao", style="automatico")
    # 100x73 pedido numa arte 1:1 -> 100x100, com aviso
    p = out["pattern"]
    assert p["width_mm"] == pytest.approx(100.0, abs=1e-3)
    assert p["height_mm"] == pytest.approx(100.0, abs=1.0)
    assert "SIZE_HEIGHT_RECOMPUTED_FROM_WIDTH" in out["metrics"]["size_model"]["warnings"]


def test_build_arte_deslocada_nao_sai_do_bastidor():
    """Regressao: arte longe da origem do canvas nao pode ficar deslocada.

    A escala (mm/px) vem da LARGURA da bbox da arte; sem subtrair a origem
    (x0, y0) da bbox, um pixel em x=260 viraria 260*escala mm e a matriz
    sairia empurrada pra fora do bastidor (bug visto em producao).
    """
    # quadrado 80x60 px no canto inferior-direito de um canvas 400x400
    art = _art(_region(1, _ret(260, 250, 340, 310)))
    out = build_pattern(art, 50.0, fabric="algodao", style="automatico")

    sm = out["metrics"]["size_model"]
    assert sm["aspect_ratio_source"] == "artwork_bbox"
    eff_w = sm["effective_width_mm"]
    eff_h = sm["effective_height_mm"]
    assert eff_w == pytest.approx(50.0, abs=1e-3)

    objs = [o for o in out["pattern"]["objects"] if o.get("bbox_mm")]
    assert objs, "esperava ao menos um objeto com bbox_mm"
    min_x = min(o["bbox_mm"][0] for o in objs)
    min_y = min(o["bbox_mm"][1] for o in objs)
    max_x = max(o["bbox_mm"][0] + o["bbox_mm"][2] for o in objs)
    max_y = max(o["bbox_mm"][1] + o["bbox_mm"][3] for o in objs)

    assert -0.5 <= min_x <= 1.0, f"arte deslocada em X: min_x={min_x}"
    assert -0.5 <= min_y <= 1.0, f"arte deslocada em Y: min_y={min_y}"
    assert max_x <= eff_w + 1.0, f"arte estoura a largura: max_x={max_x} eff_w={eff_w}"
    assert max_y <= eff_h + 1.0, f"arte estoura a altura: max_y={max_y} eff_h={eff_h}"

    hoop = out.get("hoop")
    if hoop:
        assert hoop.get("overflow_x_mm", 0) == pytest.approx(0.0, abs=1e-6)
        assert hoop.get("overflow_y_mm", 0) == pytest.approx(0.0, abs=1e-6)
