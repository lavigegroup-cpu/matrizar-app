import math

import pytest

from embroidery.commands import CommandType
from embroidery.running import (
    EntryStrategy,
    RunKind,
    RunningSettings,
    RunningStitchRequest,
    generate_running,
)


def _cfg(**kw):
    base = dict(target_stitch_length_mm=2.0, min_stitch_length_mm=0.8, max_stitch_length_mm=4.0)
    base.update(kw)
    return RunningSettings(**base)


def _req(path, **kw):
    kw.setdefault("settings", _cfg())
    return RunningStitchRequest(path_mm=path, **kw)


def test_golden_preservado():
    r = generate_running(_req([[0, 0], [10, 0]], emit_initial_jump=False))
    assert [round(p.x_mm, 3) for p in r.points] == [0, 2, 4, 6, 8, 10]


def test_L_canto_aparece_explicito():
    r = generate_running(_req([[0, 0], [10, 0], [10, 10]], settings=_cfg(target_stitch_length_mm=3.0)))
    assert any(abs(p.x_mm - 10) < 0.01 and abs(p.y_mm) < 0.01 for p in r.points)
    # nao corta a diagonal do canto
    for p in r.points:
        assert not (2 < p.x_mm < 9.5 and 0.5 < p.y_mm < 9.5)


def test_reverse_mesma_geometria_ordem_invertida():
    fwd = generate_running(_req([[0, 0], [10, 0], [10, 10]]))
    rev = generate_running(_req([[0, 0], [10, 0], [10, 10]], reverse=True))
    a = [(round(p.x_mm, 4), round(p.y_mm, 4)) for p in fwd.points]
    b = [(round(p.x_mm, 4), round(p.y_mm, 4)) for p in rev.points]
    assert b == list(reversed(a))


def test_double_run_retracao():
    single = generate_running(_req([[0, 0], [10, 0]], run_kind=RunKind.SINGLE))
    double = generate_running(_req([[0, 0], [10, 0]], run_kind=RunKind.DOUBLE))
    assert double.stitch_count == 2 * single.stitch_count - 1
    # termina onde comecou (retracao)
    assert double.points[-1].distance_to(single.points[0]) < 1e-6


def test_triple_run():
    single = generate_running(_req([[0, 0], [10, 0]], run_kind=RunKind.SINGLE))
    triple = generate_running(_req([[0, 0], [10, 0]], run_kind=RunKind.TRIPLE))
    assert triple.stitch_count == 3 * single.stitch_count - 2


def test_entry_exit_definidos():
    r = generate_running(_req([[0, 0], [10, 0], [10, 10]]))
    assert r.entry_point_mm == [pytest.approx(0.0), pytest.approx(0.0)]
    assert r.exit_point_mm[0] == pytest.approx(10.0)


def test_closed_entry_igual_exit():
    circ = [[math.cos(t / 10) * 8, math.sin(t / 10) * 8] for t in range(64)]
    circ.append(circ[0])
    r = generate_running(_req(circ, closed=True))
    assert r.entry_point_mm == r.exit_point_mm


def test_curva_deviation_dentro_do_limite():
    arco = [[20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a))] for a in range(200, 341, 4)]
    r = generate_running(_req(arco, settings=_cfg(max_curve_deviation_mm=0.6)))
    assert r.max_path_deviation_mm <= 0.6
    assert "CURVE_DEVIATION_EXCEEDED" not in r.warnings


def test_stats_coerentes():
    r = generate_running(_req([[0, 0], [30, 0]]))
    assert r.min_actual_length_mm > 0
    assert r.min_actual_length_mm <= r.avg_actual_length_mm <= r.max_actual_length_mm
    assert r.p50_length_mm > 0


def test_comandos_jump_e_stitch():
    r = generate_running(_req([[0, 0], [10, 0]], object_id=7, thread_color_id=2))
    assert r.commands[0].type == CommandType.JUMP
    assert all(c.object_id == 7 for c in r.commands)
    assert all(c.type == CommandType.STITCH for c in r.commands[1:])


def test_path_nan_levanta():
    with pytest.raises(ValueError):
        generate_running(_req([[0, 0], [float("nan"), 1], [10, 0]]))


def test_path_degenerado():
    r = generate_running(_req([[5, 5], [5, 5], [5, 5]]))
    assert r.stitch_count == 0
    assert "PATH_DEGENERATE" in r.warnings


def test_serializacao_roundtrip():
    r = generate_running(_req([[0, 0], [10, 0], [10, 10]]))
    d = r.to_dict()
    assert d["stitch_count"] == r.stitch_count
    assert len(d["points"]) == r.stitch_count
    assert "entry_point_mm" in d and "seam_index" in d
