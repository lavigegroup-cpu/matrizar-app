import math

import pytest

from embroidery.running import RunKind, RunningSettings, RunningStitchRequest, generate_running
from tests.running_fixtures import PATHS

VALIDOS = [k for k in PATHS if k != "25_invalido_nan"]


@pytest.mark.parametrize("nome", VALIDOS)
def test_fixture_gera_running_coerente(nome):
    fx = PATHS[nome]
    req = RunningStitchRequest(
        path_mm=fx["path_mm"],
        closed=fx.get("closed", False),
        reverse=fx.get("reverse", False),
        settings=RunningSettings(target_stitch_length_mm=2.2, min_stitch_length_mm=0.8, max_stitch_length_mm=4.5),
        object_id=1,
        thread_color_id=0,
    )
    r = generate_running(req)

    # sem NaN / Inf
    for p in r.points:
        assert math.isfinite(p.x_mm) and math.isfinite(p.y_mm)

    if "03_reta_curta" in nome:
        assert r.stitch_count == 2
        return

    assert r.stitch_count >= 2
    # comprimentos plausiveis
    for i in range(r.stitch_count - 1):
        d = r.points[i].distance_to(r.points[i + 1])
        assert d > 1e-6
        assert d <= 7.0  # nada absurdo
    # desvio da curva controlado
    assert r.max_path_deviation_mm <= 1.5
    # fechados: entry == exit, gap de fechamento e ponto normal
    if fx.get("closed"):
        assert r.closed
        assert r.entry_point_mm == r.exit_point_mm
        gap = r.points[-1].distance_to(r.points[0])
        assert 0.3 <= gap <= 6.0


def test_fixture_25_nan_levanta():
    with pytest.raises(ValueError):
        generate_running(
            RunningStitchRequest(path_mm=PATHS["25_invalido_nan"]["path_mm"], settings=RunningSettings())
        )


def test_reverse_fixture_inverte_ordem():
    fx = PATHS["18_reverse"]
    base = generate_running(RunningStitchRequest(path_mm=fx["path_mm"], settings=RunningSettings(target_stitch_length_mm=2.2)))
    rev = generate_running(RunningStitchRequest(path_mm=fx["path_mm"], reverse=True, settings=RunningSettings(target_stitch_length_mm=2.2)))
    a = [(round(p.x_mm, 3), round(p.y_mm, 3)) for p in base.points]
    b = [(round(p.x_mm, 3), round(p.y_mm, 3)) for p in rev.points]
    assert b == list(reversed(a))


def test_loop_fechamento_minusculo_nao_gera_microstitch():
    fx = PATHS["19_loop_fechamento_minusculo"]
    r = generate_running(
        RunningStitchRequest(path_mm=fx["path_mm"], closed=True, settings=RunningSettings(target_stitch_length_mm=3.0))
    )
    for i in range(r.stitch_count - 1):
        assert r.points[i].distance_to(r.points[i + 1]) >= 0.3
