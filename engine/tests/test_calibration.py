"""Fase 13A — infraestrutura de calibracao. NENHUM preset e alterado nesta fase."""
from __future__ import annotations

import io
import json
import zipfile

import pytest

from embroidery.calibration import (
    CALIBRATION_VERSION,
    DEFEITOS,
    gerar_kit,
    gerar_sugestoes,
    kit_v1_samples,
    montar_zip,
)
from embroidery.version import VALIDATION_STATUS


def test_versao_e_status():
    assert CALIBRATION_VERSION == "calibration-v1"
    assert VALIDATION_STATUS == ("UNVERIFIED", "TESTING", "VERIFIED", "REJECTED")


def test_kit_tem_todos_os_grupos():
    S = kit_v1_samples()
    grupos = {s["group"].split("-")[0] for s in S}
    assert {"A", "B", "C", "D", "E", "F", "G", "H", "I"} <= grupos
    ids = [s["test_id"] for s in S]
    assert len(ids) == len(set(ids)), "test_id duplicado"
    assert len(S) >= 30


@pytest.mark.parametrize("stitch", ["running", "satin", "fill"])
def test_kit_cobre_cada_tipo_de_ponto(stitch):
    assert any(s["stitch_type"] == stitch for s in kit_v1_samples())


def test_kit_tem_underlay_compensation_detalhe_e_combo():
    grp = {s["group"] for s in kit_v1_samples()}
    assert "D-compensation" in grp
    assert "E-underlay-satin" in grp
    assert "F-underlay-fill" in grp
    assert "H-detalhe" in grp
    assert "I-arte-real" in grp


@pytest.mark.parametrize(
    ("fabric", "fmt"),
    [("algodao", "dst"), ("toalha", "pes"), ("malha", "jef")],
)
def test_gerar_kit_para_alvos_primarios(fabric, fmt):
    kit = gerar_kit(fabric=fabric, machine={"brand": "Brother", "model": "PE900"}, formato=fmt)
    man = kit["manifest"]
    assert man["calibration_version"] == "calibration-v1"
    assert man["physical_validation_pending"] is True
    assert man["fabric"] == fabric
    assert man["format"] == fmt
    assert man["sample_count"] == len(kit["samples"])
    # a maioria das amostras exporta
    ok = sum(1 for s in kit["samples"] if s["export_ok"])
    assert ok >= man["sample_count"] - 8
    # snapshot de parametros presente (nao alteramos preset, so registramos)
    for s in kit["samples"]:
        assert "settings_snapshot" in s
        assert s["engine_version"] and s["exporter_version"]


def test_manifest_e_ficha_deterministicos():
    a = gerar_kit(fabric="algodao", machine={"m": "x"}, formato="pes")
    b = gerar_kit(fabric="algodao", machine={"m": "x"}, formato="pes")
    assert a["manifest"] == b["manifest"]
    assert a["ficha_html"] == b["ficha_html"]
    assert a["manifest"]["checksum"] == b["manifest"]["checksum"]


def test_zip_deterministico_e_estruturado():
    kit = gerar_kit(fabric="toalha", machine={"m": "x"}, formato="dst")
    z1 = montar_zip(kit)
    z2 = montar_zip(gerar_kit(fabric="toalha", machine={"m": "x"}, formato="dst"))
    assert z1 == z2
    zf = zipfile.ZipFile(io.BytesIO(z1))
    nomes = zf.namelist()
    assert any(n.endswith("manifest.json") for n in nomes)
    assert any(n.endswith("ficha.html") for n in nomes)
    assert any(n.endswith(".dst") for n in nomes)
    assert any(n.endswith("preview.png") for n in nomes)
    man = json.loads(zf.read(next(n for n in nomes if n.endswith("manifest.json"))))
    assert man["sample_count"] == kit["manifest"]["sample_count"]


def test_ficha_tem_escala_e_defeitos():
    kit = gerar_kit(fabric="malha", machine={"m": "x"}, formato="jef")
    h = kit["ficha_html"]
    assert "COBERTURA" in h and "ACABAMENTO" in h
    assert "APROVADO" in h and "REPROVADO" in h
    for d in ("FABRIC_PUCKERING", "POOR_COVERAGE", "SATIN_GAPS"):
        assert d in h
    assert "Largura fisica medida" in h


def test_formato_invalido_erro():
    with pytest.raises(ValueError):
        gerar_kit(fabric="algodao", machine={}, formato="vp3")


# --- sugestoes (Fase 13B usa; nao aplica nada) ---
def test_sugestoes_sao_deterministicas_e_nao_aplicam():
    defeitos = {
        "C-fill": {"POOR_COVERAGE": 4, "STITCHES_VISIBLE": 2},
        "B-satin": {"SATIN_GAPS": 3, "THREAD_BREAK": 1},
    }
    a = gerar_sugestoes(defeitos)
    b = gerar_sugestoes(defeitos)
    assert a == b
    assert all(s["auto_apply"] is False for s in a)
    codes = {(s["group"], s["defect"]) for s in a}
    assert ("C-fill", "POOR_COVERAGE") in codes
    assert ("B-satin", "SATIN_GAPS") in codes
    # THREAD_BREAK (1 ocorrencia) fica abaixo do limite
    assert ("B-satin", "THREAD_BREAK") not in codes
    # fatores externos marcados
    ext = gerar_sugestoes({"x": {"LOOPING": 3}})
    assert ext[0]["likely_external_factor"] is True


def test_todos_defeitos_conhecidos_tem_regra_ou_fallback():
    for d in DEFEITOS:
        out = gerar_sugestoes({"g": {d: 3}})
        assert out and out[0]["defect"] == d


# --- nada de preset foi modificado ---
def test_presets_intactos():
    from embroidery.fabric import FABRIC_DEFAULTS
    from embroidery.presets import DEFAULTS

    assert FABRIC_DEFAULTS["algodao"]["pull_compensation_mm"] == 0.0
    assert DEFAULTS["fill_row_spacing_mm"] == 0.42
    assert DEFAULTS["satin_spacing_mm"] == 0.4
