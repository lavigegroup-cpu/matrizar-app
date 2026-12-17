import pytest

from embroidery.checksum import pattern_checksum
from embroidery.hoop import validar_bastidor
from embroidery.presets import DEFAULTS, PresetResolver


# ---- HoopValidator -------------------------------------------------------
def test_hoop_cabe():
    r = validar_bastidor(80, 60, 100, 100, margin_mm=5)
    assert r.fits
    assert r.overflow_x_mm == 0


def test_hoop_nao_cabe():
    r = validar_bastidor(120, 60, 100, 100, margin_mm=5)
    assert not r.fits
    assert r.overflow_x_mm > 0
    assert r.overflow_y_mm == 0


def test_hoop_margem_afeta_resultado():
    assert validar_bastidor(95, 95, 100, 100, margin_mm=0).fits
    assert not validar_bastidor(95, 95, 100, 100, margin_mm=5).fits


# ---- PresetResolver ----------------------------------------------------
def test_defaults_completos():
    rp = PresetResolver().resolve("algodao", "logo", "automatico").to_dict()
    for k in DEFAULTS:
        assert k in rp


def test_estilo_minimalista_aumenta_ponto():
    base = PresetResolver().resolve("algodao", "logo", "automatico").running_target_length_mm
    mini = PresetResolver().resolve("algodao", "logo", "minimalista").running_target_length_mm
    assert mini > base


def test_fabric_preset_sobrepoe():
    rp = PresetResolver(
        fabric_preset={"min_feature_mm": 2.5, "max_stitch_mm": 6.0, "pull_compensation_mm": 0.4}
    ).resolve("toalha", "logo", "automatico")
    assert rp.min_feature_mm == 2.5
    assert rp.max_stitch_length_mm == 6.0
    assert rp.pull_compensation_mm == 0.4


def test_digitizing_preset_sobrepoe():
    rp = PresetResolver(
        digitizing_preset={"parameters": {"running_target_length_mm": 9.9}}
    ).resolve("algodao", "logo", "automatico")
    assert rp.running_target_length_mm == 9.9


# ---- checksum --------------------------------------------------------------
def test_checksum_estavel():
    a = pattern_checksum("abc", 100, 73, "algodao", "automatico", 1)
    b = pattern_checksum("abc", 100, 73, "algodao", "automatico", 1)
    assert a == b


def test_checksum_muda_com_tamanho_tecido_estilo():
    base = pattern_checksum("abc", 100, 73, "algodao", "automatico", 1)
    assert pattern_checksum("abc", 120, 88, "algodao", "automatico", 1) != base
    assert pattern_checksum("abc", 100, 73, "malha", "automatico", 1) != base
    assert pattern_checksum("abc", 100, 73, "algodao", "contorno", 1) != base
    assert pattern_checksum("xyz", 100, 73, "algodao", "automatico", 1) != base
