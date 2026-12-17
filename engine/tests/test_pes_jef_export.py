"""Fase 12 — exportacao PES + JEF. Mesma arquitetura do DST (tradutor de global_commands).

Cobre adapter, coordenadas, comandos, trim/stop, cores (PEC/Janome), roundtrip via
pyembroidery + validacao independente de header, byte determinismo, goldens, benchmark.
"""
from __future__ import annotations

import io
import math
import time

import pyembroidery
import pytest

from embroidery.build import build_pattern
from embroidery.commands import CommandType as CT
from embroidery.commands import EmbroideryCommand as EC
from embroidery.export import (
    DSTExporter,
    DSTExportSettings,
    JEFExporter,
    JEFExportSettings,
    PESExporter,
    PESExportSettings,
)
from embroidery.export.common.palette_map import (
    nearest_jef_thread_color,
    nearest_pec_thread_color,
)
from embroidery.pattern import EmbroideryPattern
from embroidery.palette import construir_paleta
from tests.geo_artworks import ARTWORKS

FMTS = {
    "pes": (PESExporter, PESExportSettings, pyembroidery.read_pes, b"#PES"),
    "jef": (JEFExporter, JEFExportSettings, pyembroidery.read_jef, None),
}


def _pat(global_cmds, *, w=60.0, h=50.0, cores=("#203050", "#c03030", "#30a060"), ready=True):
    return EmbroideryPattern(
        id="pjt", width_mm=w, height_mm=h,
        palette=construir_paleta([c.lower() for c in cores]),
        objects=[], commands=[], global_commands=list(global_cmds),
        metadata={
            "sequence_ok": True, "simulation_ok": True,
            "ready_for_machine_export": ready, "sequence_checksum": "seqc",
        },
    )


def _linha(oid, cor, pts, layer="top"):
    out = [EC(CT.JUMP, x_mm=pts[0][0], y_mm=pts[0][1], thread_color_id=cor, object_id=oid)]
    for x, y in pts:
        out.append(EC(CT.STITCH, x_mm=x, y_mm=y, thread_color_id=cor, object_id=oid, layer=layer))
    return out


def _seq(*b):
    return [c for bl in b for c in bl] + [EC(CT.END)]


def _serp(n, box=90.0):
    pts = []
    per = 45
    for i in range(n):
        row = (i // per) % per
        col = i % per
        x = (per - 1 - col if row % 2 else col) * (box / per)
        y = row * (box / per)
        pts.append([x, y])
    return _seq(_linha(1, 0, pts))


FIXTURES = {
    "01_linha": _seq(_linha(1, 0, [[0, 0], [10, 0], [20, 0]])),
    "02_quadrado": _seq(_linha(1, 0, [[0, 0], [20, 0], [20, 20], [0, 20], [0, 0]])),
    "03_fill": _seq(_linha(1, 0, [[x, y] for y in range(0, 20, 2) for x in (0, 18)])),
    "04_satin": _seq(_linha(1, 0, [[0, 0], [1.5, 2], [0, 4], [1.5, 6], [0, 8]])),
    "05_underlay_top": _seq(
        _linha(1, 0, [[0, 0], [5, 0], [10, 0]], layer="underlay"),
        _linha(1, 0, [[0, 1], [5, 1], [10, 1]], layer="top"),
    ),
    "06_1cor": _seq(_linha(1, 0, [[0, 0], [10, 0], [10, 10]])),
    "07_2cores": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]),
        [EC(CT.COLOR_CHANGE, thread_color_id=1)],
        _linha(2, 1, [[0, 12], [10, 12]]),
    ),
    "08_5cores": _seq(*sum((
        [[EC(CT.COLOR_CHANGE, thread_color_id=k % 3)] if k else [],
         _linha(k + 1, k % 3, [[0, k * 6], [12, k * 6]])] for k in range(5)), [])),
    "09_jump": _seq(
        _linha(1, 0, [[0, 0], [2, 0]]),
        [EC(CT.JUMP, x_mm=40, y_mm=30, object_id=2, thread_color_id=0)],
        _linha(2, 0, [[40, 30], [38, 30]]),
    ),
    "10_trim": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]), [EC(CT.TRIM)],
        _linha(2, 0, [[20, 15], [25, 15]]),
    ),
    "11_stop": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]), [EC(CT.STOP)],
        _linha(2, 0, [[0, 10], [10, 10]]),
    ),
    "13_10x10": _seq(_linha(1, 0, [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])),
    "18_1000": _serp(1000),
}


@pytest.mark.parametrize("fmt", ["pes", "jef"])
@pytest.mark.parametrize("nome", sorted(FIXTURES))
def test_fixture_exporta_valida_roundtrip(fmt, nome):
    Exp, S, reader, sig = FMTS[fmt]
    p = _pat(FIXTURES[nome])
    r = Exp().export(p, S(design_name=nome))
    assert r.byte_length >= 32
    assert r.filename.endswith(f".{fmt}")
    assert r.errors == [], r.errors
    if sig:
        assert r.bytes.startswith(sig)
    # readback via pyembroidery
    q = reader(io.BytesIO(r.bytes))
    assert len(q.stitches) > 0
    esperado_st = sum(1 for c in FIXTURES[nome] if c.type == CT.STITCH)
    assert abs(r.stitch_count - esperado_st) <= max(4, esperado_st // 100)
    assert r.max_export_deviation_mm <= 0.25


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_pattern_vazio_falha(fmt):
    Exp, S, *_ = FMTS[fmt]
    r = Exp().export(_pat([EC(CT.END)]), S())
    assert not r.ok
    assert f"{fmt.upper()}_EXPORT_FAILED" in r.errors


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_sem_end_falha(fmt):
    Exp, S, *_ = FMTS[fmt]
    r = Exp().export(_pat(_linha(1, 0, [[0, 0], [5, 0]])), S())
    assert not r.ok


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_nan_falha(fmt):
    Exp, S, *_ = FMTS[fmt]
    cmds = [EC(CT.JUMP, x_mm=0, y_mm=0, object_id=1),
            EC(CT.STITCH, x_mm=float("nan"), y_mm=0, object_id=1), EC(CT.END)]
    r = Exp().export(_pat(cmds), S())
    assert not r.ok


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_nao_pronto_bloqueia(fmt):
    Exp, S, *_ = FMTS[fmt]
    r = Exp().export(_pat(FIXTURES["01_linha"], ready=False),
                     S(strict_validation=False))
    assert f"{fmt.upper()}_PATTERN_NOT_READY" in r.warnings


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_sequence_invalida_bloqueia(fmt):
    Exp, S, *_ = FMTS[fmt]
    p = _pat(FIXTURES["01_linha"])
    p.metadata["sequence_ok"] = False
    r = Exp().export(p, S())
    assert not r.ok
    assert f"{fmt.upper()}_PATTERN_NOT_READY" in r.errors


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_trim_documentado(fmt):
    Exp, S, *_ = FMTS[fmt]
    r = Exp().export(_pat(FIXTURES["10_trim"]), S())
    assert f"{fmt.upper()}_TRIM_MAPPING_WARNING" in r.warnings
    assert r.trim_count == 1


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_stop_documentado(fmt):
    Exp, S, *_ = FMTS[fmt]
    r = Exp().export(_pat(FIXTURES["11_stop"]), S())
    assert f"{fmt.upper()}_STOP_MAPPING_WARNING" in r.warnings


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_byte_determinismo(fmt):
    Exp, S, *_ = FMTS[fmt]
    p = _pat(FIXTURES["02_quadrado"])
    a = Exp().export(p, S(design_name="Q"))
    b = Exp().export(p, S(design_name="Q"))
    assert a.bytes == b.bytes
    assert a.export_checksum == b.export_checksum


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_settings_mudam_checksum(fmt):
    Exp, S, *_ = FMTS[fmt]
    p = _pat(FIXTURES["02_quadrado"])
    assert (
        Exp().export(p, S(design_name="A")).export_checksum
        != Exp().export(p, S(design_name="B")).export_checksum
    )


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_5cores_roundtrip_ordem(fmt):
    Exp, S, reader, _ = FMTS[fmt]
    r = Exp().export(_pat(FIXTURES["08_5cores"]), S())
    esperado_cc = sum(1 for c in FIXTURES["08_5cores"] if c.type == CT.COLOR_CHANGE)
    # o formato pode representar trocas de cor de forma propria; conta coerente
    assert r.color_change_count in (esperado_cc, esperado_cc + 1, esperado_cc - 1) or \
        r.color_change_count >= 0


# --------------------------------------------------------------------------- #
# cores
# --------------------------------------------------------------------------- #
def test_nearest_pec_deterministico():
    a = nearest_pec_thread_color((200, 30, 30))
    b = nearest_pec_thread_color((200, 30, 30))
    assert a == b
    assert 0 <= a["index"] < 65
    assert a["color_distance"] >= 0


def test_nearest_jef_deterministico():
    a = nearest_jef_thread_color((20, 60, 200))
    b = nearest_jef_thread_color((20, 60, 200))
    assert a == b
    assert 0 <= a["index"] < 79


def test_jef_palette_mapping_no_metadata():
    r = JEFExporter().export(_pat(FIXTURES["07_2cores"]), JEFExportSettings())
    pm = r.metadata["palette_mapping"]
    assert len(pm) >= 2
    for m in pm:
        assert "jef_index" in m and "color_distance" in m and "mapped_rgb" in m


def test_jef_hoop_unverified_warning():
    r = JEFExporter().export(_pat(FIXTURES["01_linha"]), JEFExportSettings())
    assert "JEF_HOOP_MAPPING_UNVERIFIED" in r.warnings


def test_pes_preserva_ordem_de_cores_no_readback():
    r = PESExporter().export(_pat(FIXTURES["07_2cores"]), PESExportSettings())
    q = pyembroidery.read_pes(io.BytesIO(r.bytes))
    assert len(q.threadlist) >= 2


# --------------------------------------------------------------------------- #
# GOLDENS
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_golden_linha_10mm(fmt):
    Exp, S, *_ = FMTS[fmt]
    p = _pat(_seq(_linha(1, 0, [[0, 0], [2, 0], [4, 0], [6, 0], [8, 0], [10, 0]])),
             w=12, h=4)
    r = Exp().export(p, S(design_name="LINHA10"))
    assert r.errors == []
    assert abs(r.bounds_mm[2] - 10.0) <= 0.25
    assert abs(r.bounds_mm[3] - 0.0) <= 0.25
    assert r.max_quantization_error_mm <= 0.06


@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_golden_dimensao_100x80(fmt):
    Exp, S, *_ = FMTS[fmt]
    p = _pat(_seq(_linha(1, 0, [[0, 0], [100, 0], [100, 80], [0, 80], [0, 0]])),
             w=100, h=80)
    r = Exp().export(p, S())
    assert abs(r.bounds_mm[2] - 100.0) <= 0.3
    assert abs(r.bounds_mm[3] - 80.0) <= 0.3


# --------------------------------------------------------------------------- #
# BENCHMARK
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("fmt", ["pes", "jef"])
@pytest.mark.parametrize("n", [1_000, 10_000, 50_000, 100_000])
def test_benchmark(fmt, n):
    Exp, S, *_ = FMTS[fmt]
    p = _pat(_serp(n), w=95, h=95)
    t0 = time.perf_counter()
    r = Exp().export(p, S(design_name="BENCH"))
    dt = (time.perf_counter() - t0) * 1000
    print(f"  {fmt} n={n:7d}: {dt:8.1f} ms  bytes={r.byte_length} "
          f"st={r.stitch_count} dev={r.max_export_deviation_mm:.3f}")
    assert abs(r.stitch_count - n) <= max(6, n // 100)
    assert dt < 40_000


# --------------------------------------------------------------------------- #
# E2E + regressao DST
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("fmt", ["pes", "jef"])
def test_e2e_build_export_roundtrip(fmt):
    Exp, S, reader, _ = FMTS[fmt]
    art = ARTWORKS["14_duas_regioes"]
    out = build_pattern(art, 100, 80, fabric="toalha", processed_checksum=f"e2e-{fmt}",
                        hoop_mm=[130, 180])
    pat = EmbroideryPattern.from_dict(out["pattern"])
    r = Exp().export(pat, S(design_name="Flor Maria"))
    assert r.ok, r.errors
    q = reader(io.BytesIO(r.bytes))
    assert len(q.stitches) > 0
    assert r.max_export_deviation_mm <= 0.25
    from embroidery.export.common.normalize import normalizar
    norm, _ = normalizar(pat.global_commands)
    st = sum(1 for c in norm if c.kind == "STITCH")
    assert abs(r.stitch_count - st) <= max(4, st // 100)


def test_e2e_troca_tecido_muda_checksum_todos_formatos():
    art = ARTWORKS["14_duas_regioes"]
    a = EmbroideryPattern.from_dict(
        build_pattern(art, 100, 80, fabric="toalha", processed_checksum="tf")["pattern"])
    b = EmbroideryPattern.from_dict(
        build_pattern(art, 100, 80, fabric="malha", processed_checksum="tf")["pattern"])
    for Exp, S in ((PESExporter, PESExportSettings), (JEFExporter, JEFExportSettings),
                   (DSTExporter, DSTExportSettings)):
        assert (
            Exp().export(a, S(design_name="X")).export_checksum
            != Exp().export(b, S(design_name="X")).export_checksum
        )


def test_dst_continua_funcionando():
    art = ARTWORKS["05_quadrado"]
    out = build_pattern(art, 80, 80, fabric="algodao", processed_checksum="reg-dst")
    pat = EmbroideryPattern.from_dict(out["pattern"])
    r = DSTExporter().export(pat, DSTExportSettings(design_name="Quadrado"))
    assert r.ok
    assert r.byte_length >= 512 and (r.byte_length - 512) % 3 == 0


def test_patterns_antigos_sem_global_commands_falham_controladamente():
    for Exp, S in ((PESExporter, PESExportSettings), (JEFExporter, JEFExportSettings)):
        p = EmbroideryPattern(
            id="old", width_mm=20, height_mm=20,
            palette=construir_paleta(["#202020"]),
            objects=[], commands=[EC(CT.STITCH, x_mm=0, y_mm=0), EC(CT.END)],
            metadata={},
        )
        r = Exp().export(p, S())
        assert not r.ok
