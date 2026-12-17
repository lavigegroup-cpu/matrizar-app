"""Fase 8 — underlay + pull compensation + presets por tecido.

Cobre: identidade da compensacao (comp 0), preservacao de holes, densidade do
underlay < densidade do top, resolucao de presets por tecido e diferenca real
de pattern entre ALGODAO e MALHA.
"""
from __future__ import annotations

import math

import pytest
from shapely.geometry import Polygon

from embroidery.build import build_pattern
from embroidery.compensation import CompensationSettings, compensar, validar_compensacao
from embroidery.fabric import FABRIC_DEFAULTS, resolver_tecido
from embroidery.presets import PresetResolver
from embroidery.underlay import UnderlaySettings, generate_underlay
from tests.geo_artworks import ARTWORKS

# --------------------------------------------------------------------------- #
# Compensacao
# --------------------------------------------------------------------------- #
_QUAD = Polygon([(0, 0), (20, 0), (20, 20), (0, 20)])
_QUAD_HOLE = Polygon(
    [(0, 0), (30, 0), (30, 30), (0, 30)],
    [[(14, 14), (16, 14), (16, 16), (14, 16)]],  # hole minusculo (2x2 mm)
)


def test_compensacao_zero_e_identidade():
    res = compensar(_QUAD, "satin", CompensationSettings(pull_compensation_mm=0.0))
    assert res.changed is False
    assert res.compensation_mm == 0.0
    assert res.compensated_geometry.equals(_QUAD)
    assert validar_compensacao(res, CompensationSettings()) == []


def test_compensacao_running_e_sempre_identidade():
    res = compensar(_QUAD, "running", CompensationSettings(pull_compensation_mm=0.9))
    assert res.changed is False
    assert res.compensated_geometry.equals(_QUAD)


def test_compensacao_expande_o_corpo():
    res = compensar(_QUAD, "satin", CompensationSettings(pull_compensation_mm=0.4))
    assert res.changed is True
    assert res.compensated_geometry.area > _QUAD.area


def test_compensacao_clampa_no_maximo():
    res = compensar(
        _QUAD, "fill", CompensationSettings(pull_compensation_mm=5.0, max_pull_compensation_mm=1.2)
    )
    assert "COMPENSATION_TOO_LARGE" in res.warnings
    assert res.compensation_mm <= 1.2 + 1e-9


def test_compensacao_avisa_hole_colapsando():
    res = compensar(_QUAD_HOLE, "fill", CompensationSettings(pull_compensation_mm=1.2))
    assert "COMPENSATION_HOLE_COLLAPSED" in res.warnings


# --------------------------------------------------------------------------- #
# Underlay
# --------------------------------------------------------------------------- #
def test_underlay_none_sem_estrategia():
    r = generate_underlay(kind="fill", geom=_QUAD, settings=UnderlaySettings(strategies=[]))
    assert r.stitch_count == 0
    assert r.commands == []


def test_center_walk_perto_da_centerline():
    cl = [[0.0, 10.0], [20.0, 10.0]]
    r = generate_underlay(
        kind="satin", geom=_QUAD, settings=UnderlaySettings(strategies=["center_walk"]),
        centerline_mm=cl, object_id=1, thread_color_id=0,
    )
    assert r.stitch_count >= 2
    ys = [c.y_mm for c in r.commands if c.x_mm is not None]
    assert max(abs(y - 10.0) for y in ys) < 1.0


def test_edge_walk_dentro_do_inset():
    r = generate_underlay(
        kind="satin", geom=_QUAD,
        settings=UnderlaySettings(strategies=["edge_walk"], inset_mm=1.0),
        object_id=1, thread_color_id=0,
    )
    assert r.stitch_count >= 2
    inset = _QUAD.buffer(-0.5)
    for c in r.commands:
        if c.x_mm is not None:
            assert inset.buffer(0.6).contains(Polygon().union(_QUAD).centroid.__class__(c.x_mm, c.y_mm))


def test_zigzag_underlay_menos_denso_que_top_satin():
    art = ARTWORKS["06_retangulo_estreito"]
    top = build_pattern(art, 90, 90, fabric="algodao", processed_checksum="z")
    malha = build_pattern(art, 90, 90, fabric="malha", processed_checksum="z")
    m = malha["metrics"]
    if m["underlay_stitch_count"]:
        assert m["underlay_stitch_count"] < m["top_stitch_count"]


# --------------------------------------------------------------------------- #
# Presets por tecido
# --------------------------------------------------------------------------- #
def test_resolver_tecido_conhece_os_8_tecidos():
    for slug in ("algodao", "malha", "toalha", "jeans", "moletom", "feltro", "bone", "delicado"):
        fs = resolver_tecido(slug, None, None)
        assert fs.fabric_type == slug
        assert fs.preset_version >= 1


def test_bone_pede_validacao_fisica():
    fs = resolver_tecido("bone", None, None)
    assert "CAP_PHYSICAL_VALIDATION_REQUIRED" in fs.warnings


def test_algodao_e_baseline_identidade():
    fs = resolver_tecido("algodao", None, None)
    assert fs.pull_compensation_mm == 0.0


def test_preset_resolver_expoe_underlay_e_compensation():
    rp = PresetResolver().resolve("malha", None, "automatico")
    us = rp.to_underlay_settings("satin")
    cs = rp.to_compensation_settings("satin")
    assert us.strategies  # malha tem underlay de satin
    assert cs.pull_compensation_mm > 0
    assert rp.to_compensation_settings("running").pull_compensation_mm == 0.0


def test_resolved_from_marca_origem():
    rp = PresetResolver(fabric_preset={"pull_compensation_mm": 0.5}).resolve("algodao", None, None)
    assert rp.fabric.resolved_from == "db_fabric_preset"
    assert rp.fabric.pull_compensation_mm == 0.5


# --------------------------------------------------------------------------- #
# Diferenca real de pattern entre tecidos
# --------------------------------------------------------------------------- #
def test_algodao_vs_malha_muda_o_pattern():
    art = ARTWORKS["08_letra_O"]
    a = build_pattern(art, 90, 90, fabric="algodao", processed_checksum="c")
    b = build_pattern(art, 90, 90, fabric="malha", processed_checksum="c")
    assert a["checksum"] != b["checksum"]
    # a malha adiciona estabilizacao (underlay) e/ou compensacao
    assert (
        b["metrics"]["underlay_stitch_count"] > 0
        or b["metrics"]["compensated_object_count"] > 0
        or b["metrics"]["top_stitch_count"] != a["metrics"]["top_stitch_count"]
    )


def test_mesmo_tecido_mesmo_resultado():
    art = ARTWORKS["05_quadrado"]
    a = build_pattern(art, 90, 90, fabric="toalha", processed_checksum="d")
    b = build_pattern(art, 90, 90, fabric="toalha", processed_checksum="d")
    assert a["checksum"] == b["checksum"]
    assert a["metrics"]["total_stitch_count"] == b["metrics"]["total_stitch_count"]


def test_metrica_total_bate_com_soma():
    art = ARTWORKS["08_letra_O"]
    m = build_pattern(art, 90, 90, fabric="toalha", processed_checksum="e")["metrics"]
    assert m["total_stitch_count"] == m["top_stitch_count"] + m["underlay_stitch_count"]
    assert m["physical_validation_pending"] is True
    assert m["fabric_preset_physical_status"] == "UNVERIFIED"


def test_underlay_commands_tem_layer_underlay():
    art = ARTWORKS["08_letra_O"]
    out = build_pattern(art, 90, 90, fabric="toalha", processed_checksum="f")
    cmds = out["pattern"]["commands"]
    layers = {c.get("layer", "top") for c in cmds}
    if out["metrics"]["underlay_stitch_count"]:
        assert "underlay" in layers
