import math
import time

import pytest
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.prepared import prep

from embroidery.fill import FillRequest, FillSettings, generate_fill
from tests.fill_fixtures import ANGLES, FIXTURES

NOMES = list(FIXTURES)
BLOQUEIO = {"FILL_REGION_TOO_SMALL", "FILL_TOO_NARROW", "FILL_STITCH_LIMIT_EXCEEDED", "FILL_ROW_INVALID"}


def _poly(n):
    p = FIXTURES[n]
    return p if p.is_valid else p.buffer(0)


def _holes(poly):
    hs = []
    for g in (poly.geoms if poly.geom_type == "MultiPolygon" else [poly]):
        for anel in g.interiors:
            hp = Polygon(anel)
            if hp.area > 1e-6:
                hs.append(prep(hp.buffer(-0.15)))
    return hs


@pytest.mark.parametrize("nome", NOMES)
def test_fixture_fill(nome):
    poly = _poly(nome)
    s = FillSettings(row_spacing_mm=0.6, angle_deg=ANGLES.get(nome, 0.0))
    r = generate_fill(FillRequest(polygon=poly, settings=s, object_id=1, thread_color_id=0))

    # sem NaN
    for p in r.points:
        assert math.isfinite(p.x_mm) and math.isfinite(p.y_mm)

    if BLOQUEIO & set(r.warnings):
        assert r.stitch_count == 0
        return

    assert r.stitch_count >= 2
    assert r.row_count >= 1
    dentro = prep(poly.buffer(0.5))
    holes = _holes(poly)
    passo = max(1, len(r.points) // 300)
    for k in range(0, len(r.points), passo):
        p = Point(r.points[k].x_mm, r.points[k].y_mm)
        assert dentro.contains(p), f"{nome}: ponto fora"
        assert not any(h.contains(p) for h in holes), f"{nome}: ponto no hole"

    # roundtrip
    d = r.to_dict()
    assert len(d["points"]) == r.stitch_count


# ---- property tests (paths deterministicos) --------------------------
def _poligono_pseudo(seed: int) -> Polygon:
    s = (seed * 2654435761) & 0xFFFFFFFF
    pts = []
    for i in range(7):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        r = 6 + (s / 0x7FFFFFFF) * 10
        ang = 2 * math.pi * i / 7
        pts.append((20 + r * math.cos(ang), 20 + r * math.sin(ang)))
    p = Polygon(pts)
    return p if p.is_valid else p.buffer(0)


@pytest.mark.parametrize("seed", range(10))
def test_propriedades_poligonos_arbitrarios(seed):
    poly = _poligono_pseudo(seed + 1)
    s = FillSettings(row_spacing_mm=0.8, target_stitch_length_mm=3.0, max_stitch_length_mm=4.5)
    r = generate_fill(FillRequest(polygon=poly, settings=s, object_id=1))
    assert r.stitch_count >= 2
    dentro = prep(poly.buffer(0.6))
    for p in r.points:
        assert math.isfinite(p.x_mm) and math.isfinite(p.y_mm)
        assert dentro.contains(Point(p.x_mm, p.y_mm))
    # sem stitch absurdamente longo (fora warning)
    for i in range(r.stitch_count - 1):
        d = r.points[i].distance_to(r.points[i + 1])
        assert d <= 60.0


def test_angulo_muda_geometria():
    poly = Polygon([(0, 0), (30, 0), (30, 20), (0, 20)])
    a = generate_fill(FillRequest(polygon=poly, settings=FillSettings(row_spacing_mm=1.0, angle_deg=0.0), object_id=1))
    b = generate_fill(FillRequest(polygon=poly, settings=FillSettings(row_spacing_mm=1.0, angle_deg=45.0), object_id=1))
    assert [p.to_dict() for p in a.points] != [p.to_dict() for p in b.points]


@pytest.mark.parametrize("side", [10, 50, 100])
def test_benchmark_fill(side, capsys):
    poly = Polygon([(0, 0), (side, 0), (side, side), (0, side)])
    t0 = time.perf_counter()
    r = generate_fill(FillRequest(polygon=poly, settings=FillSettings(row_spacing_mm=0.42), object_id=1))
    ms = (time.perf_counter() - t0) * 1000
    with capsys.disabled():
        print(f"  fill {side}x{side} mm: {ms:7.1f} ms  rows={r.row_count} stitches={r.stitch_count}")
    assert ms < 2000


def test_benchmark_muitos_vertices(capsys):
    poly = Polygon(
        [(30 + 25 * math.cos(2 * math.pi * i / 5000), 30 + 25 * math.sin(2 * math.pi * i / 5000)) for i in range(5000)]
    )
    t0 = time.perf_counter()
    r = generate_fill(FillRequest(polygon=poly, settings=FillSettings(row_spacing_mm=0.6), object_id=1))
    ms = (time.perf_counter() - t0) * 1000
    with capsys.disabled():
        print(f"  fill 5000 verts: {ms:7.1f} ms  stitches={r.stitch_count}")
    assert ms < 3000
