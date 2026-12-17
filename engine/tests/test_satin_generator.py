import math

import pytest
from shapely.geometry import LineString, Point, Polygon
from shapely.prepared import prep

from embroidery.commands import CommandType
from embroidery.satin import SatinRequest, SatinSettings, StartSide, generate_satin


def _ribbon(cl, w):
    return LineString(cl).buffer(w / 2.0, cap_style=2, join_style=2)


def _cfg(**kw):
    base = dict(spacing_mm=0.5, min_stitch_length_mm=0.5)
    base.update(kw)
    return SatinSettings(**base)


def _req(cl, w, **kw):
    kw.setdefault("settings", _cfg())
    return SatinRequest(polygon=_ribbon(cl, w), centerline_mm=[list(p) for p in cl], object_id=1, thread_color_id=0, **kw)


# ---- goldens -------------------------------------------------------------
def test_golden_coluna_reta():
    cl = [[i, 0] for i in range(0, 21)]
    r = generate_satin(_req(cl, 4.0))
    assert r.pair_count >= 30
    assert r.width_min_mm == pytest.approx(4.0, abs=0.3)
    assert r.width_max_mm == pytest.approx(4.0, abs=0.3)
    assert "SATIN_RAIL_CROSSING" not in r.warnings
    # spacing longitudinal ~ 0.5 (avanco entre pares no mesmo rail)
    assert 0.2 <= r.spacing_mm <= 0.8
    # entry != exit, ambos dentro
    poly = _ribbon(cl, 4.0)
    inside = prep(poly.buffer(0.4))
    assert inside.contains(Point(*r.entry_point_mm))
    assert inside.contains(Point(*r.exit_point_mm))


def test_golden_reverse_inverte_ordem_longitudinal():
    cl = [[15 * math.cos(math.radians(a)), 15 * math.sin(math.radians(a))] for a in range(200, 321, 4)]
    fwd = generate_satin(_req(cl, 3.0))
    rev = generate_satin(_req(cl, 3.0, reverse=True))
    assert fwd.stitch_count == pytest.approx(rev.stitch_count, abs=6)
    # a entrada do reverse fica perto da saida do forward
    d = math.hypot(fwd.exit_point_mm[0] - rev.entry_point_mm[0], fwd.exit_point_mm[1] - rev.entry_point_mm[1])
    assert d < 6.0


def test_golden_split_quando_largura_alta():
    cl = [[i, 0] for i in range(0, 19)]
    sem = generate_satin(_req(cl, 3.0, settings=_cfg(split_threshold_mm=5.0)))
    com = generate_satin(_req(cl, 6.5, settings=_cfg(split_threshold_mm=5.0)))
    assert sem.split_count == 0
    assert com.split_count >= com.pair_count  # ao menos 1 split por par


def test_golden_taper_sem_microstitch_no_fim():
    cl = [[i * 1.0, 0] for i in range(0, 26)]
    # largura afunilando ate ~0.1 mm nas pontas -> constroi poligono manual
    n = len(cl)
    esq = [(c[0], 0.05 + 2.5 * math.sin(math.pi * i / (n - 1))) for i, c in enumerate(cl)]
    dir_ = [(c[0], -(0.05 + 2.5 * math.sin(math.pi * i / (n - 1)))) for i, c in enumerate(cl)][::-1]
    poly = Polygon(esq + dir_)
    r = generate_satin(
        SatinRequest(polygon=poly, centerline_mm=[list(p) for p in cl], settings=_cfg(), object_id=1)
    )
    assert r.stitch_count > 0
    assert r.taper_start and r.taper_end
    if r.stitch_count >= 2:
        segs = [r.points[i].distance_to(r.points[i + 1]) for i in range(r.stitch_count - 1)]
        # nenhum microstitch absurdo
        assert min(segs) > 0.05


def test_hard_max_bloqueia():
    cl = [[i, 0] for i in range(0, 16)]
    r = generate_satin(_req(cl, 11.0, settings=_cfg(hard_max_width_mm=9.0)))
    assert r.stitch_count == 0
    assert "SATIN_TOO_WIDE" in r.warnings


def test_too_narrow_bloqueia():
    cl = [[i, 0] for i in range(0, 16)]
    r = generate_satin(_req(cl, 0.6, settings=_cfg(min_width_mm=1.0)))
    assert r.stitch_count == 0
    assert "SATIN_TOO_NARROW" in r.warnings


def test_branch_bloqueia():
    cl = [[i, 0] for i in range(0, 16)]
    r = generate_satin(_req(cl, 3.0, branched=True))
    assert r.stitch_count == 0
    assert "SATIN_BRANCHED_CENTERLINE" in r.warnings


def test_centerline_fora_bloqueia():
    poly = _ribbon([[0, 0], [20, 0]], 3.0)
    r = generate_satin(
        SatinRequest(polygon=poly, centerline_mm=[[0, 40], [20, 40]], settings=_cfg(), object_id=1)
    )
    assert r.stitch_count == 0
    assert "SATIN_CENTERLINE_INVALID" in r.warnings


def test_hole_ambiguo_bloqueia():
    poly = Polygon(
        [(-2, -3), (24, -3), (24, 3), (-2, 3)], [[(8, -1.3), (14, -1.3), (14, 1.3), (8, 1.3)]]
    )
    r = generate_satin(
        SatinRequest(polygon=poly, centerline_mm=[[i, 0] for i in range(0, 23)], settings=_cfg(), object_id=1)
    )
    assert r.stitch_count == 0
    assert "SATIN_HOLE_AMBIGUOUS" in r.warnings


def test_limite_de_stitches_aborta():
    cl = [[i * 0.5, 0] for i in range(0, 4000)]  # ~2000 mm
    r = generate_satin(_req(cl, 3.0, settings=_cfg(max_stitches_per_object=2000)))
    assert r.stitch_count == 0
    assert "SATIN_STITCH_LIMIT_EXCEEDED" in r.warnings


def test_start_side_left_e_right():
    cl = [[i, 0] for i in range(0, 16)]
    l = generate_satin(_req(cl, 3.0, start_side=StartSide.LEFT_FIRST))
    rr = generate_satin(_req(cl, 3.0, start_side=StartSide.RIGHT_FIRST))
    assert l.start_side == "left"
    assert rr.start_side == "right"
    assert l.entry_point_mm != rr.entry_point_mm


def test_comandos_jump_stitch():
    r = generate_satin(_req([[i, 0] for i in range(0, 16)], 3.0))
    assert r.commands[0].type == CommandType.JUMP
    assert all(c.type == CommandType.STITCH for c in r.commands[1:])
    assert all(c.object_id == 1 for c in r.commands)


def test_serializacao_roundtrip():
    r = generate_satin(_req([[i, 0] for i in range(0, 16)], 3.0))
    d = r.to_dict()
    assert d["stitch_count"] == r.stitch_count
    assert "width_avg_mm" in d and "start_side" in d and "entry_point_mm" in d


def test_determinismo():
    a = generate_satin(_req([[i, 0] for i in range(0, 16)], 3.0))
    b = generate_satin(_req([[i, 0] for i in range(0, 16)], 3.0))
    assert [p.to_dict() for p in a.points] == [p.to_dict() for p in b.points]
