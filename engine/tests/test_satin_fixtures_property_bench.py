import math
import time

import pytest
from shapely.geometry import LineString, Point
from shapely.prepared import prep

from embroidery.satin import SatinRequest, SatinSettings, StartSide, generate_satin
from embroidery.satin.rails import detectar_rail_crossing
from tests.satin_fixtures import FIXTURES, MODES

NOMES = list(FIXTURES)
BLOQUEIO = {
    "SATIN_TOO_NARROW", "SATIN_TOO_WIDE", "SATIN_SHARP_TURN_UNSUPPORTED",
    "SATIN_BRANCHED_CENTERLINE", "SATIN_HOLE_AMBIGUOUS", "SATIN_CENTERLINE_INVALID",
    "SATIN_STITCH_LIMIT_EXCEEDED", "SATIN_TIP_TOO_SHARP", "SATIN_STITCH_TOO_LONG",
}


@pytest.mark.parametrize("nome", NOMES)
def test_fixture_satin(nome):
    fx = FIXTURES[nome]
    poly = fx["polygon"]
    if not poly.is_valid:
        poly = poly.buffer(0)
    md = MODES.get(nome, {})
    r = generate_satin(
        SatinRequest(
            polygon=poly,
            centerline_mm=fx["centerline_mm"],
            branched=fx.get("branched", False),
            settings=SatinSettings(spacing_mm=0.45),
            object_id=1, thread_color_id=0,
            reverse=md.get("reverse", False),
            start_side=StartSide(md["start_side"]) if "start_side" in md else StartSide.AUTO,
        )
    )
    for p in r.points:
        assert math.isfinite(p.x_mm) and math.isfinite(p.y_mm)

    if r.stitch_count == 0:
        assert BLOQUEIO & set(r.warnings), (nome, r.warnings)
        return

    assert r.stitch_count >= 4
    assert r.width_avg_mm > 0
    # os pontos ficam dentro/proximos do poligono
    dentro = prep(poly.buffer(0.8))
    passo = max(1, len(r.points) // 200)
    fora = sum(1 for k in range(0, len(r.points), passo) if not dentro.contains(Point(r.points[k].x_mm, r.points[k].y_mm)))
    assert fora <= max(1, len(r.points[::passo]) // 12)
    # sem stitch absurdo
    for i in range(r.stitch_count - 1):
        assert r.points[i].distance_to(r.points[i + 1]) <= 20.0
    d = r.to_dict()
    assert len(d["points"]) == r.stitch_count


# ---- property tests (colunas determinísticas) ------------------------
def _coluna_pseudo(seed: int):
    s = (seed * 2654435761) & 0xFFFFFFFF
    cl = []
    x = y = 0.0
    ang = 0.0
    for i in range(24):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        ang += ((s / 0x7FFFFFFF) - 0.5) * 0.5
        x += 1.5 * math.cos(ang)
        y += 1.5 * math.sin(ang)
        cl.append([x, y])
    poly = LineString(cl).buffer(1.6, cap_style=2, join_style=1)
    return cl, poly


@pytest.mark.parametrize("seed", range(10))
def test_propriedades_colunas_arbitrarias(seed):
    cl, poly = _coluna_pseudo(seed + 1)
    if not poly.is_valid:
        poly = poly.buffer(0)
    r = generate_satin(
        SatinRequest(polygon=poly, centerline_mm=cl, settings=SatinSettings(spacing_mm=0.5), object_id=1)
    )
    if r.stitch_count == 0:
        assert r.warnings
        return
    for p in r.points:
        assert math.isfinite(p.x_mm) and math.isfinite(p.y_mm)
    assert r.width_min_mm >= 0
    dentro = prep(poly.buffer(1.0))
    for p in r.points[::3]:
        assert dentro.contains(Point(p.x_mm, p.y_mm))


def test_reverse_preserva_cobertura():
    cl = [[15 * math.cos(math.radians(a)), 15 * math.sin(math.radians(a))] for a in range(200, 331, 4)]
    poly = LineString(cl).buffer(1.5, cap_style=2)
    a = generate_satin(SatinRequest(polygon=poly, centerline_mm=[list(p) for p in cl], settings=SatinSettings(spacing_mm=0.5), object_id=1))
    b = generate_satin(SatinRequest(polygon=poly, centerline_mm=[list(p) for p in cl], settings=SatinSettings(spacing_mm=0.5), object_id=1, reverse=True))
    assert abs(a.pair_count - b.pair_count) <= 2
    assert abs(a.path_length_mm - b.path_length_mm) / max(a.path_length_mm, 1) < 0.1


@pytest.mark.parametrize("mm", [20, 50, 100, 500])
def test_benchmark_satin(mm, capsys):
    cl = [[i * (mm / 40.0), 0] for i in range(41)]
    poly = LineString(cl).buffer(1.75, cap_style=2)
    t0 = time.perf_counter()
    r = generate_satin(SatinRequest(polygon=poly, centerline_mm=[list(p) for p in cl], settings=SatinSettings(spacing_mm=0.45), object_id=1))
    ms = (time.perf_counter() - t0) * 1000
    with capsys.disabled():
        print(f"  satin {mm:>3} mm: {ms:8.1f} ms  pairs={r.pair_count} stitches={r.stitch_count}")
    assert ms < 4000
