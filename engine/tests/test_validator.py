from embroidery.commands import CommandType, EmbroideryCommand
from embroidery.geometry import construir_poligono
from embroidery.objects import EmbroideryObject
from embroidery.palette import construir_paleta
from embroidery.pattern import EmbroideryPattern
from embroidery.validator import validar_pattern


def _obj(oid, color_id, poly, strategy="fill_candidate"):
    g = construir_poligono(poly).poligono
    minx, miny, maxx, maxy = g.bounds
    return EmbroideryObject(
        id=oid, source_region_id=oid, thread_color_id=color_id, color_hex="#000000",
        role="filled_region", strategy=strategy, order_hint=0,
        bbox_mm=[minx, miny, maxx - minx, maxy - miny], geometry=g,
        analysis={"classification": "FILLED_REGION"},
    )


def _pat(objs, cmds, w=50, h=50, cores=1):
    return EmbroideryPattern(
        id="p", width_mm=w, height_mm=h, palette=construir_paleta(["#000000"] * cores),
        objects=objs, commands=cmds, metadata={},
    )


def test_ok_basico():
    p = _pat([_obj(1, 0, [[1, 1], [10, 1], [10, 10], [1, 10], [1, 1]])], [EmbroideryCommand(CommandType.END)])
    r = validar_pattern(p)
    assert r.ok


def test_dimensoes_invalidas():
    p = _pat([], [], w=0)
    r = validar_pattern(p)
    assert not r.ok
    assert any(i.code == "INVALID_DIMENSIONS" for i in r.errors)


def test_cor_inexistente():
    p = _pat([_obj(1, 3, [[1, 1], [5, 1], [5, 5], [1, 5], [1, 1]])], [])
    r = validar_pattern(p)
    assert any(i.code == "COLOR_REF_INVALID" for i in r.errors)


def test_objeto_fora_da_area():
    p = _pat([_obj(1, 0, [[60, 60], [90, 60], [90, 90], [60, 90], [60, 60]])], [])
    r = validar_pattern(p)
    assert any(i.code == "OBJECT_OUT_OF_BOUNDS" for i in r.warnings)


def test_comando_nan():
    p = _pat(
        [],
        [EmbroideryCommand(CommandType.STITCH, x_mm=float("nan"), y_mm=1), EmbroideryCommand(CommandType.END)],
    )
    r = validar_pattern(p)
    assert any(i.code == "COMMAND_NAN" for i in r.errors)


def test_sem_end():
    p = _pat([], [EmbroideryCommand(CommandType.STITCH, x_mm=1, y_mm=1)])
    r = validar_pattern(p)
    assert any(i.code == "MISSING_END" for i in r.warnings)


def test_estrategia_desconhecida():
    p = _pat([_obj(1, 0, [[1, 1], [5, 1], [5, 5], [1, 5], [1, 1]], strategy="unplanned")], [])
    r = validar_pattern(p)
    assert any(i.code == "UNKNOWN_STRATEGY" for i in r.warnings)
