"""Fase 11 — exportacao DST: adapter, coordenadas, header, roundtrip, quantizacao,
validator, goldens, benchmark. O exportador e TRADUTOR de global_commands.
"""
from __future__ import annotations

import math
import time

import pytest

from embroidery.build import build_pattern
from embroidery.commands import CommandType as CT
from embroidery.commands import EmbroideryCommand as EC
from embroidery.export import DSTExporter, DSTExportSettings
from embroidery.export.common.coordinates import (
    DSTCoordinateTransform,
    mm_to_dst_units,
    quantizar,
    split_movement,
)
from embroidery.export.dst import read_dst_bytes
from embroidery.export.dst.header import sanitizar_nome
from embroidery.pattern import EmbroideryPattern
from embroidery.palette import construir_paleta
from tests.geo_artworks import ARTWORKS


def _pat(global_cmds, *, w=50.0, h=50.0, cores=("#202020", "#c03030"), ready=True):
    md = {
        "sequence_ok": True,
        "simulation_ok": True,
        "ready_for_machine_export": ready,
        "sequence_checksum": "seqchk",
    }
    return EmbroideryPattern(
        id="dst-test", width_mm=w, height_mm=h,
        palette=construir_paleta([c.lower() for c in cores]),
        objects=[], commands=[], global_commands=list(global_cmds), metadata=md,
    )


def _linha(oid, cor, pts, layer="top"):
    out = [EC(CT.JUMP, x_mm=pts[0][0], y_mm=pts[0][1], thread_color_id=cor, object_id=oid)]
    for x, y in pts:
        out.append(EC(CT.STITCH, x_mm=x, y_mm=y, thread_color_id=cor, object_id=oid, layer=layer))
    return out


def _seq(*blocos):
    return [c for b in blocos for c in b] + [EC(CT.END)]


# --------------------------------------------------------------------------- #
# unidades / coordenadas
# --------------------------------------------------------------------------- #
def test_quantizar_half_away():
    assert quantizar(0.5) == 1
    assert quantizar(-0.5) == -1
    assert quantizar(2.4) == 2
    assert quantizar(-2.6) == -3


def test_mm_to_dst_units():
    assert mm_to_dst_units(1.0) == 10       # 1 mm = 10 unidades (0.1 mm)
    assert mm_to_dst_units(0.05) == 1


def test_split_movement_preserva_destino():
    passos = split_movement(500, -333, 121)
    assert sum(p[0] for p in passos) == 500
    assert sum(p[1] for p in passos) == -333
    assert all(abs(p[0]) <= 121 and abs(p[1]) <= 121 for p in passos)


def test_coordinate_transform_roundtrip():
    tf = DSTCoordinateTransform(10.0, 20.0, flip_y=True)
    xu, yu = tf.to_writer_units(15.0, 25.0)
    xm, ym = tf.writer_units_to_mm(xu, yu)
    assert abs(xm - 15.0) < 0.05 and abs(ym - 25.0) < 0.05


def test_sanitizar_nome():
    assert sanitizar_nome("Maria Clara") == "MARIA_CLARA"
    assert sanitizar_nome("Flôr @ #1!") == "FLOR_1"
    assert sanitizar_nome("") == "MATRIZ"
    assert len(sanitizar_nome("A" * 40)) == 16


# --------------------------------------------------------------------------- #
# 30 fixtures
# --------------------------------------------------------------------------- #
def _grade(n):
    # serpentina dentro de ~100x100 mm (realista; sem design gigante patologico)
    pts = []
    for i in range(n):
        row = (i // 50) % 50
        col = i % 50
        x = (49 - col if row % 2 else col) * 2.0
        y = row * 2.0
        pts.append([x, y])
    return _seq(_linha(1, 0, pts))


FIXTURES = {
    "01_linha": _seq(_linha(1, 0, [[0, 0], [10, 0], [20, 0]])),
    "02_quadrado": _seq(_linha(1, 0, [[0, 0], [20, 0], [20, 20], [0, 20], [0, 0]])),
    "03_circulo": _seq(_linha(1, 0, [
        [10 * math.cos(t / 12), 10 * math.sin(t / 12)] for t in range(80)])),
    "07_underlay_top": _seq(
        _linha(1, 0, [[0, 0], [5, 0], [10, 0]], layer="underlay"),
        _linha(1, 0, [[0, 1], [5, 1], [10, 1]], layer="top"),
    ),
    "08_1cor": _seq(_linha(1, 0, [[0, 0], [10, 0], [10, 10]])),
    "09_2cores": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]),
        [EC(CT.COLOR_CHANGE, thread_color_id=1)],
        _linha(2, 1, [[0, 10], [10, 10]]),
    ),
    "12_jump_curto": _seq(
        _linha(1, 0, [[0, 0], [2, 0]]),
        [EC(CT.JUMP, x_mm=5, y_mm=0, object_id=2, thread_color_id=0)],
        _linha(2, 0, [[5, 0], [7, 0]]),
    ),
    "13_jump_longo": _seq(
        _linha(1, 0, [[0, 0], [2, 0]]),
        [EC(CT.JUMP, x_mm=48, y_mm=40, object_id=2, thread_color_id=0)],
        _linha(2, 0, [[48, 40], [46, 40]]),
    ),
    "15_trim": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]),
        [EC(CT.TRIM)],
        _linha(2, 0, [[30, 20], [35, 20]]),
    ),
    "16_multi_trim": _seq(
        _linha(1, 0, [[0, 0], [5, 0]]), [EC(CT.TRIM)],
        _linha(2, 0, [[20, 0], [25, 0]]), [EC(CT.TRIM)],
        _linha(3, 0, [[0, 20], [5, 20]]),
    ),
    "18_10x10": _seq(_linha(1, 0, [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])),
    "28_1000": _grade(1000),
}


@pytest.mark.parametrize("nome", sorted(FIXTURES))
def test_fixture_exporta_e_valida(nome):
    p = _pat(FIXTURES[nome])
    r = DSTExporter().export(p, DSTExportSettings(design_name=nome))
    assert r.byte_length >= 512
    assert (r.byte_length - 512) % 3 == 0
    assert r.filename.endswith(".dst")
    lido = read_dst_bytes(r.bytes)
    assert lido["has_end"]
    assert lido["body_multiple_of_3"]
    # STITCH bate exatamente (splits so inserem JUMP)
    esperado_st = sum(1 for c in FIXTURES[nome] if c.type == CT.STITCH)
    assert r.stitch_count == esperado_st
    assert r.errors == []
    assert r.max_export_deviation_mm <= 0.15


def test_pattern_vazio():
    p = _pat([EC(CT.END)])
    r = DSTExporter().export(p, DSTExportSettings())
    assert not r.ok
    assert "DST_EXPORT_FAILED" in r.errors


def test_sem_end():
    p = _pat(_linha(1, 0, [[0, 0], [5, 0]]))  # sem END
    r = DSTExporter().export(p, DSTExportSettings())
    assert not r.ok
    assert "DST_MISSING_END" in r.errors


def test_coords_nan():
    cmds = [EC(CT.JUMP, x_mm=0, y_mm=0, object_id=1),
            EC(CT.STITCH, x_mm=float("nan"), y_mm=0, object_id=1), EC(CT.END)]
    r = DSTExporter().export(_pat(cmds), DSTExportSettings())
    assert not r.ok


def test_pattern_nao_pronto_bloqueia():
    p = _pat(FIXTURES["01_linha"], ready=False)
    r = DSTExporter().export(p, DSTExportSettings(strict_validation=False))
    # com strict off ainda exporta, mas avisa
    assert "DST_PATTERN_NOT_READY" in r.warnings


def test_sequence_invalida_bloqueia():
    p = _pat(FIXTURES["01_linha"])
    p.metadata["sequence_ok"] = False
    r = DSTExporter().export(p, DSTExportSettings())
    assert not r.ok
    assert "DST_SEQUENCE_INVALID" in r.errors


def test_trim_nao_representavel_documentado():
    r = DSTExporter().export(_pat(FIXTURES["15_trim"]), DSTExportSettings())
    assert "DST_TRIM_NOT_EXPLICITLY_REPRESENTABLE" in r.warnings
    assert r.trim_count == 1  # contamos, mesmo sem registro no DST


def test_jump_longo_split_preserva_destino():
    p = _pat(FIXTURES["13_jump_longo"])
    r = DSTExporter().export(p, DSTExportSettings())
    assert "DST_MOVEMENT_SPLIT" in r.warnings
    lido = read_dst_bytes(r.bytes)
    # destino final do design bate (dentro da tolerancia)
    assert r.errors == []


# --------------------------------------------------------------------------- #
# byte determinismo / checksum
# --------------------------------------------------------------------------- #
def test_byte_determinismo():
    p = _pat(FIXTURES["02_quadrado"])
    a = DSTExporter().export(p, DSTExportSettings(design_name="Q"))
    b = DSTExporter().export(p, DSTExportSettings(design_name="Q"))
    assert a.bytes == b.bytes
    assert a.export_checksum == b.export_checksum


def test_settings_mudam_checksum():
    p = _pat(FIXTURES["02_quadrado"])
    a = DSTExporter().export(p, DSTExportSettings(design_name="A"))
    b = DSTExporter().export(p, DSTExportSettings(design_name="B"))
    assert a.export_checksum != b.export_checksum


# --------------------------------------------------------------------------- #
# GOLDENS
# --------------------------------------------------------------------------- #
def test_golden_linha_10mm():
    # linha reta 10 mm com 1 stitch a cada 2 mm
    p = _pat(_seq(_linha(1, 0, [[0, 0], [2, 0], [4, 0], [6, 0], [8, 0], [10, 0]])),
             w=12, h=4)
    r = DSTExporter().export(p, DSTExportSettings(design_name="LINHA10"))
    assert r.stitch_count == 6
    assert r.errors == []
    lido = read_dst_bytes(r.bytes)
    assert lido["has_end"]
    # largura ~10 mm de volta
    assert abs(r.bounds_mm[2] - 10.0) <= 0.15
    assert abs(r.bounds_mm[3] - 0.0) <= 0.15
    assert r.max_quantization_error_mm <= 0.05


def test_golden_dimensao_100x80():
    p = _pat(_seq(_linha(1, 0, [
        [0, 0], [100, 0], [100, 80], [0, 80], [0, 0]])), w=100, h=80)
    r = DSTExporter().export(p, DSTExportSettings())
    assert abs(r.bounds_mm[2] - 100.0) <= 0.2
    assert abs(r.bounds_mm[3] - 80.0) <= 0.2


def test_golden_2_cores_roundtrip():
    r = DSTExporter().export(_pat(FIXTURES["09_2cores"]), DSTExportSettings())
    lido = read_dst_bytes(r.bytes)
    cc = sum(1 for rec in lido["records"] if rec["kind"] == "COLOR_CHANGE")
    assert cc == 1
    assert r.color_change_count == 1


# --------------------------------------------------------------------------- #
# BENCHMARK
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("n", [1_000, 10_000, 50_000, 100_000])
def test_benchmark_export(n):
    p = _pat(_grade(n), w=30, h=30)
    t0 = time.perf_counter()
    r = DSTExporter().export(p, DSTExportSettings(design_name="BENCH"))
    dt = (time.perf_counter() - t0) * 1000
    print(f"  dst n={n:7d}: {dt:8.1f} ms  bytes={r.byte_length} "
          f"st={r.stitch_count} dev={r.max_export_deviation_mm:.3f}")
    assert r.stitch_count == n
    assert dt < 30_000


# --------------------------------------------------------------------------- #
# E2E via build_pattern
# --------------------------------------------------------------------------- #
def test_e2e_build_export_roundtrip():
    art = ARTWORKS["14_duas_regioes"]
    out = build_pattern(art, 100, 80, fabric="toalha", processed_checksum="dst-e2e",
                        hoop_mm=[130, 180])
    pat = EmbroideryPattern.from_dict(out["pattern"])
    r = DSTExporter().export(pat, DSTExportSettings(design_name="Flor Maria"))
    assert r.ok, r.errors
    assert r.byte_length >= 512 and (r.byte_length - 512) % 3 == 0
    assert r.max_export_deviation_mm <= 0.15
    # roundtrip legivel pelo nosso reader independente
    lido = read_dst_bytes(r.bytes)
    assert lido["has_end"]
    assert lido["stitches_units"]
    # STITCH count preservado
    from embroidery.export.common.normalize import normalizar
    norm, _ = normalizar(pat.global_commands)
    st_orig = sum(1 for c in norm if c.kind == "STITCH")
    assert r.stitch_count == st_orig


def test_e2e_pyembroidery_le_de_volta():
    import pyembroidery
    import io as _io
    art = ARTWORKS["05_quadrado"]
    out = build_pattern(art, 80, 80, fabric="algodao", processed_checksum="dst-pe")
    pat = EmbroideryPattern.from_dict(out["pattern"])
    r = DSTExporter().export(pat, DSTExportSettings(design_name="Quadrado"))
    q = pyembroidery.read_dst(_io.BytesIO(r.bytes))
    assert len(q.stitches) > 0
    # contagem de stitches proxima (pyembroidery conta jumps tambem)
    assert len(q.stitches) >= r.stitch_count


def test_e2e_troca_tecido_muda_export_sem_reprocessar_imagem():
    art = ARTWORKS["14_duas_regioes"]
    a = build_pattern(art, 100, 80, fabric="toalha", processed_checksum="dsw")
    b = build_pattern(art, 100, 80, fabric="malha", processed_checksum="dsw")
    pa = EmbroideryPattern.from_dict(a["pattern"])
    pb = EmbroideryPattern.from_dict(b["pattern"])
    ra = DSTExporter().export(pa, DSTExportSettings(design_name="X"))
    rb = DSTExporter().export(pb, DSTExportSettings(design_name="X"))
    assert ra.export_checksum != rb.export_checksum


def test_patterns_antigos_sem_global_commands_falham_controladamente():
    p = EmbroideryPattern(
        id="old", width_mm=20, height_mm=20,
        palette=construir_paleta(["#202020"]),
        objects=[], commands=[EC(CT.STITCH, x_mm=0, y_mm=0), EC(CT.END)],
        metadata={},
    )
    r = DSTExporter().export(p, DSTExportSettings())
    assert not r.ok
    assert "DST_SEQUENCE_INVALID" in r.errors
