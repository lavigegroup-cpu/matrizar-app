"""Fase 10 — simulacao final: interpreter, timeline, checkpoints, seek, renderer,
timing, analise de densidade/microstitch/long stitch/jump, validator, goldens,
property tests e benchmark.
"""
from __future__ import annotations

import base64
import time

import pytest

from embroidery.build import build_pattern
from embroidery.commands import CommandType as CT
from embroidery.commands import EmbroideryCommand as EC
from embroidery.palette import construir_paleta
from embroidery.pattern import EmbroideryPattern
from embroidery.simulation import (
    MachineTimingProfile,
    simular_pattern,
    timeline_compacta,
    validar_simulacao,
)
from tests.geo_artworks import ARTWORKS


# --------------------------------------------------------------------------- #
def _pat(global_cmds, *, w=50.0, h=50.0, cores=("#202020", "#c03030")):
    return EmbroideryPattern(
        id="sim-test", width_mm=w, height_mm=h,
        palette=construir_paleta([c.lower() for c in cores]),
        objects=[], commands=[], global_commands=list(global_cmds), metadata={},
    )


def _linha(oid, cor, pts, layer="top"):
    out = [EC(CT.JUMP, x_mm=pts[0][0], y_mm=pts[0][1], thread_color_id=cor, object_id=oid)]
    for x, y in pts:
        out.append(EC(CT.STITCH, x_mm=x, y_mm=y, thread_color_id=cor, object_id=oid, layer=layer))
    return out


def _seq(*blocos):
    return [c for b in blocos for c in b] + [EC(CT.END)]


# --------------------------------------------------------------------------- #
# 1-30 fixtures
# --------------------------------------------------------------------------- #
FIXTURES = {
    "01_linha": _seq(_linha(1, 0, [[0, 0], [10, 0], [20, 0]])),
    "02_fill": _seq(_linha(1, 0, [[0, i] for i in range(0, 20, 2)])),
    "03_satin": _seq(_linha(1, 0, [[0, 0], [1, 2], [0, 4], [1, 6]])),
    "04_rfs": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]),
        _linha(2, 0, [[0, i] for i in range(0, 10, 2)]),
        _linha(3, 0, [[20, 0], [21, 2], [20, 4]]),
    ),
    "05_underlay_top": _seq(
        _linha(1, 0, [[0, 0], [5, 0], [10, 0]], layer="underlay"),
        _linha(1, 0, [[0, 1], [5, 1], [10, 1]], layer="top"),
    ),
    "06_2cores": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]),
        [EC(CT.COLOR_CHANGE, thread_color_id=1)],
        _linha(2, 1, [[0, 10], [10, 10]]),
    ),
    "08_trim": _seq(
        _linha(1, 0, [[0, 0], [10, 0]]),
        [EC(CT.TRIM)],
        _linha(2, 0, [[40, 40], [45, 40]]),
    ),
    "09_long_jump": _seq(
        _linha(1, 0, [[0, 0], [2, 0]]),
        [EC(CT.JUMP, x_mm=49, y_mm=49, object_id=2, thread_color_id=0)],
        _linha(2, 0, [[49, 49], [48, 49]]),
    ),
    "17_microcluster": _seq(_linha(1, 0, [[i * 0.2, 0] for i in range(40)])),
    "18_longstitch": _seq(_linha(1, 0, [[0, 0], [30, 0], [30, 30]])),
    "28_cmd_invalido": _seq(
        _linha(1, 0, [[0, 0], [5, 0]]),
        [EC(CT.STITCH, x_mm=float("nan"), y_mm=0, object_id=1)],
    ),
    "29_end_no_meio": [
        *_linha(1, 0, [[0, 0], [5, 0]]), EC(CT.END),
        *_linha(2, 0, [[10, 0], [15, 0]]), EC(CT.END),
    ],
    "30_apos_end": [*_linha(1, 0, [[0, 0], [5, 0]]), EC(CT.END),
                    EC(CT.STITCH, x_mm=9, y_mm=9, object_id=1)],
}


@pytest.mark.parametrize("nome", sorted(FIXTURES))
def test_fixture_interpreta_sem_crash(nome):
    r = simular_pattern(_pat(FIXTURES[nome]))
    assert r.total_seconds >= 0
    assert isinstance(r.to_metadata(), dict)
    # timeline monotonica
    t = -1.0
    for ev in r.events:
        assert ev.start_time + 1e-9 >= t or ev.type in ("TRIM", "COLOR_CHANGE", "STOP")
        t = max(t, ev.end_time)


def test_end_no_meio_marca_comando_apos_end():
    r = simular_pattern(_pat(FIXTURES["29_end_no_meio"]))
    assert "SIMULATION_COMMAND_AFTER_END" in r.errors


def test_comando_apos_end():
    r = simular_pattern(_pat(FIXTURES["30_apos_end"]))
    assert "SIMULATION_COMMAND_AFTER_END" in r.errors


def test_comando_invalido_nan():
    r = simular_pattern(_pat(FIXTURES["28_cmd_invalido"]))
    assert "SIMULATION_INVALID_COMMAND" in r.errors


def test_long_jump_warning():
    r = simular_pattern(_pat(FIXTURES["09_long_jump"]))
    assert "SIMULATION_LONG_JUMP" in r.warnings
    assert r.analysis["jumps"]["longest_mm"] > 25


def test_long_stitch_warning():
    r = simular_pattern(_pat(FIXTURES["18_longstitch"]))
    assert "SIMULATION_LONG_STITCH" in r.warnings


def test_microcluster_warning():
    r = simular_pattern(_pat(FIXTURES["17_microcluster"]))
    assert "SIMULATION_MICROSTITCH_CLUSTER" in r.warnings
    assert r.analysis["microstitch"]["top"] > 0


def test_underlay_top_contagem():
    r = simular_pattern(_pat(FIXTURES["05_underlay_top"]))
    assert r.underlay_stitch_count == 3
    assert r.top_stitch_count == 3


def test_trim_e_color_change_contam():
    r = simular_pattern(_pat(FIXTURES["06_2cores"]))
    assert r.color_change_count == 1
    r2 = simular_pattern(_pat(FIXTURES["08_trim"]))
    assert r2.trim_count == 1


# --------------------------------------------------------------------------- #
# seek / checkpoints
# --------------------------------------------------------------------------- #
def test_seek_0_e_inicial_100_e_final():
    r = simular_pattern(_pat(FIXTURES["04_rfs"]))
    s0 = r.seek_fraction(0.0)
    s1 = r.seek_fraction(1.0)
    assert s0.stitch_index == 0
    assert s1.stitch_index == r.stitch_count
    assert abs(s1.current_x_mm - r.final_state.current_x_mm) < 1e-6


def test_seek_meio_determinista():
    r = simular_pattern(_pat(FIXTURES["17_microcluster"]))
    a = r.seek_fraction(0.5)
    b = r.seek_fraction(0.5)
    assert a.to_dict() == b.to_dict()
    assert 0 <= a.stitch_index <= r.stitch_count


def test_checkpoints_existem_para_pattern_grande():
    blocos = [_linha(1, 0, [[i % 40, (i // 40) % 40] for i in range(2500)])]
    r = simular_pattern(_pat(_seq(*blocos), w=60, h=60))
    assert len(r.checkpoints) >= 2
    s = r.seek_fraction(0.7)
    assert s.stitch_index > 0


# --------------------------------------------------------------------------- #
# renderer
# --------------------------------------------------------------------------- #
def test_render_final_png_determinista():
    p = _pat(FIXTURES["04_rfs"])
    a = simular_pattern(p).to_metadata()
    b = simular_pattern(p).to_metadata()
    # metadata nao carrega o base64 (fica em .metadata cru); rende via generator
    r1 = simular_pattern(p)
    r2 = simular_pattern(p)
    assert r1.metadata["final_preview_png_base64"] == r2.metadata["final_preview_png_base64"]
    raw = base64.b64decode(r1.metadata["final_preview_png_base64"])
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_nao_altera_pattern():
    p = _pat(FIXTURES["04_rfs"])
    antes = p.to_dict()
    simular_pattern(p)
    assert p.to_dict() == antes


# --------------------------------------------------------------------------- #
# timing
# --------------------------------------------------------------------------- #
def test_tempo_considera_mais_que_stitches():
    base = _pat(_seq(_linha(1, 0, [[0, 0], [5, 0], [10, 0]])))
    com_trim = _pat(_seq(
        _linha(1, 0, [[0, 0], [5, 0], [10, 0]]),
        [EC(CT.TRIM)],
        [EC(CT.COLOR_CHANGE, thread_color_id=1)],
        _linha(2, 1, [[0, 20], [5, 20]]),
    ))
    t1 = simular_pattern(base).total_seconds
    t2 = simular_pattern(com_trim).total_seconds
    # trim + color change + stitches extras adicionam bem mais que 2 stitches
    assert t2 > t1 + 5.0


def test_timing_status_unverified():
    r = simular_pattern(_pat(FIXTURES["01_linha"]))
    assert "SIMULATION_TIMING_UNVERIFIED" in r.warnings
    assert r.to_metadata()["timing_status"] == "UNVERIFIED_DEFAULT"


# --------------------------------------------------------------------------- #
# validator + consistencia com sequence
# --------------------------------------------------------------------------- #
def test_validator_metricas_batem_com_sequence():
    cmds = FIXTURES["06_2cores"]
    r = simular_pattern(_pat(cmds))
    seq_m = {
        "total_stitch_count": sum(1 for c in cmds if c.type == CT.STITCH),
        "sequence_jump_count": sum(1 for c in cmds if c.type == CT.JUMP),
        "sequence_trim_count": sum(1 for c in cmds if c.type == CT.TRIM),
        "sequence_color_change_count": sum(1 for c in cmds if c.type == CT.COLOR_CHANGE),
    }
    errors, _ = validar_simulacao(r, seq_m)
    assert errors == []


def test_validator_detecta_divergencia():
    r = simular_pattern(_pat(FIXTURES["01_linha"]))
    errors, _ = validar_simulacao(r, {"total_stitch_count": 999})
    assert "SIMULATION_INVALID_COMMAND" in errors


# --------------------------------------------------------------------------- #
# GOLDENS
# --------------------------------------------------------------------------- #
def test_golden_metricas_exatas():
    cmds = _seq(
        [EC(CT.STITCH, x_mm=0, y_mm=0, thread_color_id=0, object_id=1),
         EC(CT.STITCH, x_mm=10, y_mm=0, thread_color_id=0, object_id=1),
         EC(CT.STITCH, x_mm=20, y_mm=0, thread_color_id=0, object_id=1),
         EC(CT.JUMP, x_mm=40, y_mm=40, thread_color_id=0, object_id=2),
         EC(CT.TRIM),
         EC(CT.COLOR_CHANGE, thread_color_id=1)],
    )
    r = simular_pattern(_pat(cmds))
    assert r.stitch_count == 3
    assert r.jump_count == 1
    assert r.trim_count == 1
    assert r.color_change_count == 1
    assert r.top_stitch_count == 3
    assert r.underlay_stitch_count == 0


def test_golden_timeline_crescente_e_final_position():
    cmds = _seq(_linha(1, 0, [[0, 0], [10, 0], [10, 10]]))
    r = simular_pattern(_pat(cmds))
    ends = [e.end_time for e in r.events]
    assert ends == sorted(ends)
    assert (round(r.final_state.current_x_mm, 3), round(r.final_state.current_y_mm, 3)) == (10.0, 10.0)


def test_golden_preview_deterministico_bytes():
    p = _pat(FIXTURES["03_satin"])
    h1 = simular_pattern(p).metadata["final_preview_png_base64"]
    h2 = simular_pattern(p).metadata["final_preview_png_base64"]
    assert h1 == h2


# --------------------------------------------------------------------------- #
# PROPERTY TESTS
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("nome", ["01_linha", "04_rfs", "06_2cores", "17_microcluster"])
def test_property_consistencia(nome):
    p = _pat(FIXTURES[nome])
    r1 = simular_pattern(p)
    r2 = simular_pattern(p)
    assert r1.to_metadata()["total_seconds"] == r2.to_metadata()["total_seconds"]
    assert r1.stitch_count == r2.stitch_count
    for ev in r1.events:
        if ev.to is not None:
            assert ev.to[0] == ev.to[0]  # not NaN
    # seek extremos
    assert r1.seek_fraction(0.0).elapsed_seconds == 0.0
    assert abs(r1.seek_fraction(1.0).elapsed_seconds - r1.total_seconds) < 1e-6


def test_property_timeline_compacta_amostra():
    blocos = [_linha(1, 0, [[i % 40, (i // 40) % 40] for i in range(5000)])]
    r = simular_pattern(_pat(_seq(*blocos), w=60, h=60))
    tl = timeline_compacta(r, max_eventos=1000)
    assert tl["event_count"] == len(r.events)
    assert len(tl["events"]) <= 1200


# --------------------------------------------------------------------------- #
# BENCHMARK
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("n", [1_000, 10_000, 50_000, 100_000])
def test_benchmark_simulacao(n):
    pts = [[i % 80, (i // 80) % 80] for i in range(n)]
    cmds = _seq(_linha(1, 0, pts))
    p = _pat(cmds, w=90, h=90)
    t0 = time.perf_counter()
    r = simular_pattern(p, render=(n <= 50_000))
    dt = (time.perf_counter() - t0) * 1000
    print(f"  sim n={n:7d}: {dt:8.1f} ms  stitches={r.stitch_count} "
          f"events={len(r.events)} t={r.total_seconds:.0f}s")
    assert r.stitch_count == n
    assert dt < 20_000


# --------------------------------------------------------------------------- #
# E2E
# --------------------------------------------------------------------------- #
def test_e2e_build_pattern_tem_simulacao():
    art = ARTWORKS["14_duas_regioes"]
    out = build_pattern(art, 100, 100, fabric="toalha", processed_checksum="sim-e2e",
                        hoop_mm=[130, 180])
    p = out["pattern"]
    assert p["embroidery_engine_version"] == "embroidery-v9-pes-jef"
    assert out["simulation"]["ok"] is True
    assert out["final_preview_png_base64"]
    assert out["simulation"]["timeline"]["event_count"] > 0
    m = out["metrics"]
    assert m["simulation_ok"] is True
    assert m["simulation_checksum"]
    assert m["estimated_machine_time_seconds"] > 0
    assert m["physical_validation_pending"] is True
    # metricas da simulacao batem com a sequencia global
    gc = p["global_commands"]
    assert m["simulation_metrics"]["stitch_count"] == sum(
        1 for c in gc if c["type"] == "STITCH"
    )


def test_e2e_troca_tecido_muda_simulacao_sem_reprocessar_imagem():
    art = ARTWORKS["14_duas_regioes"]
    a = build_pattern(art, 100, 100, fabric="toalha", processed_checksum="sw2")
    b = build_pattern(art, 100, 100, fabric="malha", processed_checksum="sw2")
    assert a["metrics"]["simulation_checksum"] != b["metrics"]["simulation_checksum"]


def test_e2e_troca_tamanho_recalcula_simulacao():
    art = ARTWORKS["14_duas_regioes"]
    a = build_pattern(art, 100, 100, fabric="algodao", processed_checksum="sz2")
    b = build_pattern(art, 150, 150, fabric="algodao", processed_checksum="sz2")
    assert a["metrics"]["simulation_checksum"] != b["metrics"]["simulation_checksum"]


def test_patterns_antigos_sem_global_commands_simulam_pelos_commands():
    p = EmbroideryPattern(
        id="old", width_mm=20, height_mm=20,
        palette=construir_paleta(["#202020"]),
        objects=[], commands=list(_linha(1, 0, [[0, 0], [5, 0], [10, 0]])) + [EC(CT.END)],
        metadata={},
    )
    r = simular_pattern(p)
    assert r.stitch_count == 3
