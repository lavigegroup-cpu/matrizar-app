import math

import pytest
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.prepared import prep

from embroidery.commands import CommandType
from embroidery.fill import AngleMode, FillRequest, FillSettings, generate_fill


def _cfg(**kw):
    base = dict(row_spacing_mm=2.0, target_stitch_length_mm=3.0, min_stitch_length_mm=1.0, max_stitch_length_mm=4.5)
    base.update(kw)
    return FillSettings(**base)


def _sq(w=20.0, h=20.0):
    return Polygon([(0, 0), (w, 0), (w, h), (0, h)])


def _donut():
    return Polygon([(0, 0), (30, 0), (30, 30), (0, 30)], [[(10, 10), (20, 10), (20, 20), (10, 20)][::-1]])


# ---- golden: numero de rows previsivel -------------------------------
def test_golden_quadrado_rows():
    r = generate_fill(FillRequest(polygon=_sq(20, 20), settings=_cfg(row_spacing_mm=2.0, angle_deg=0.0), object_id=1))
    assert r.row_count == 10          # 20 / 2
    assert r.stitch_count >= 60
    assert r.jump_count == 1          # so o JUMP de entrada
    assert r.path_length_mm == pytest.approx(200.0, rel=0.05)  # 10 rows x 20 mm


def test_golden_donut_nenhum_stitch_no_hole():
    r = generate_fill(FillRequest(polygon=_donut(), settings=_cfg(row_spacing_mm=2.0, angle_deg=0.0), object_id=1))
    hole = prep(Polygon([(10, 10), (20, 10), (20, 20), (10, 20)]).buffer(-0.1))
    assert not any(hole.contains(Point(p.x_mm, p.y_mm)) for p in r.points)
    assert r.jump_count >= 2          # atravessa o hole com JUMP em varias linhas


def test_alternancia_serpentina():
    # com alternancia: liga carreiras pela borda proxima (travel curto, poucos jumps)
    # sem alternancia: precisa cruzar a largura toda -> vira JUMP em cada carreira
    com = generate_fill(FillRequest(polygon=_sq(), settings=_cfg(alternate_rows=True), object_id=1))
    sem = generate_fill(FillRequest(polygon=_sq(), settings=_cfg(alternate_rows=False), object_id=1))
    assert com.internal_travel_mm > 0.0
    assert sem.jump_count > com.jump_count


def test_stagger_nao_alinha_colunas():
    r = generate_fill(FillRequest(polygon=_sq(20, 20), settings=_cfg(row_spacing_mm=2.0, stagger_enabled=True, stagger_fraction=0.5), object_id=1))
    # agrupa X por linha (y) e compara os X das duas primeiras linhas
    por_y: dict[float, list[float]] = {}
    for p in r.points:
        por_y.setdefault(round(p.y_mm, 2), []).append(round(p.x_mm, 3))
    linhas = [v for _, v in sorted(por_y.items())]
    assert len(linhas) >= 2
    assert set(linhas[0]) != set(linhas[1])  # nao identicas -> stagger atuou


def test_entry_exit_definidos():
    r = generate_fill(FillRequest(polygon=_sq(), settings=_cfg(), object_id=1))
    assert len(r.entry_point_mm) == 2 and len(r.exit_point_mm) == 2
    assert (r.points[0].x_mm, r.points[0].y_mm) == pytest.approx(tuple(r.entry_point_mm))


def test_reverse_muda_ordem_das_carreiras():
    a = generate_fill(FillRequest(polygon=_sq(20, 20), settings=_cfg(), object_id=1))
    b = generate_fill(FillRequest(polygon=_sq(20, 20), settings=_cfg(), object_id=1, reverse=True))
    assert a.entry_point_mm != b.entry_point_mm
    assert a.stitch_count == pytest.approx(b.stitch_count, abs=4)


def test_angulo_45_pontos_dentro_apos_rotacao_inversa():
    poly = _sq(30, 30)
    r = generate_fill(FillRequest(polygon=poly, settings=_cfg(angle_deg=45.0), object_id=1))
    dentro = prep(poly.buffer(0.4))
    assert all(dentro.contains(Point(p.x_mm, p.y_mm)) for p in r.points)
    assert r.angle_deg == 45.0


def test_multipolygon_ilhas_separadas_por_jump():
    mp = MultiPolygon([_sq(10, 20), Polygon([(20, 0), (35, 0), (35, 20), (20, 20)])])
    r = generate_fill(FillRequest(polygon=mp, settings=_cfg(), object_id=1))
    assert r.jump_count >= 2
    assert r.metadata["components"] == 2


def test_concava_L_varias_intersecoes():
    L = Polygon([(0, 0), (30, 0), (30, 10), (10, 10), (10, 30), (0, 30)])
    r = generate_fill(FillRequest(polygon=L, settings=_cfg(row_spacing_mm=2.0), object_id=1))
    assert r.stitch_count > 20
    dentro = prep(L.buffer(0.3))
    assert all(dentro.contains(Point(p.x_mm, p.y_mm)) for p in r.points)


def test_regiao_pequena_gera_warning_e_nao_borda():
    r = generate_fill(FillRequest(polygon=_sq(2.0, 2.0), settings=_cfg(min_region_mm2=9.0), object_id=1))
    assert "FILL_REGION_TOO_SMALL" in r.warnings
    assert r.stitch_count == 0


def test_regiao_estreita_warning():
    r = generate_fill(FillRequest(polygon=_sq(1.2, 20.0), settings=_cfg(min_width_mm=1.8), object_id=1))
    assert "FILL_TOO_NARROW" in r.warnings


def test_limite_de_pontos_aborta_com_elegancia():
    big = _sq(300, 300)
    r = generate_fill(FillRequest(polygon=big, settings=_cfg(row_spacing_mm=0.4, max_stitches_per_object=5000), object_id=1))
    assert "FILL_STITCH_LIMIT_EXCEEDED" in r.warnings
    assert r.stitch_count == 0


def test_comandos_stitch_e_jump():
    r = generate_fill(FillRequest(polygon=_donut(), settings=_cfg(), object_id=3, thread_color_id=1))
    tipos = {c.type for c in r.commands}
    assert CommandType.STITCH in tipos and CommandType.JUMP in tipos
    assert all(c.object_id == 3 for c in r.commands)
    assert all(c.thread_color_id == 1 for c in r.commands)


def test_determinismo():
    a = generate_fill(FillRequest(polygon=_sq(), settings=_cfg(), object_id=1))
    b = generate_fill(FillRequest(polygon=_sq(), settings=_cfg(), object_id=1))
    assert [p.to_dict() for p in a.points] == [p.to_dict() for p in b.points]


def test_serializacao_roundtrip():
    r = generate_fill(FillRequest(polygon=_sq(), settings=_cfg(), object_id=1))
    d = r.to_dict()
    assert d["stitch_count"] == r.stitch_count and d["row_count"] == r.row_count
    assert "entry_point_mm" in d and "angle_deg" in d


def test_auto_angle_deterministico():
    poly = Polygon([(0, 0), (40, 0), (40, 8), (0, 8)])  # alongado horizontal
    r = generate_fill(FillRequest(polygon=poly, settings=_cfg(angle_mode=AngleMode.AUTO), object_id=1))
    assert r.metadata["angle_source"] == "auto"
    # perpendicular ao eixo dominante (~horizontal) => ~90
    assert 80 <= r.angle_deg <= 100
