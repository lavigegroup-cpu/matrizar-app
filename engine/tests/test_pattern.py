import pytest

from embroidery.commands import CommandType, EmbroideryCommand
from embroidery.geometry import construir_poligono
from embroidery.objects import EmbroideryObject
from embroidery.palette import construir_paleta
from embroidery.pattern import EmbroideryPattern, SchemaError, validar_schema
from embroidery.plan import EmbroideryPlan, PlanItem
from embroidery.version import PATTERN_SCHEMA_VERSION


def _pattern_min() -> EmbroideryPattern:
    geom = construir_poligono([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]).poligono
    obj = EmbroideryObject(
        id=1, source_region_id=1, thread_color_id=0, color_hex="#112233",
        role="filled_region", strategy="fill_candidate", order_hint=0,
        bbox_mm=[0, 0, 10, 10], geometry=geom, analysis={"classification": "FILLED_REGION"},
    )
    return EmbroideryPattern(
        id="pattern-abc",
        width_mm=50.0,
        height_mm=30.0,
        palette=construir_paleta(["#112233"]),
        objects=[obj],
        commands=[
            EmbroideryCommand(CommandType.COLOR_CHANGE, thread_color_id=0),
            EmbroideryCommand(CommandType.JUMP, x_mm=1, y_mm=1, object_id=1),
            EmbroideryCommand(CommandType.STITCH, x_mm=3, y_mm=1, object_id=1),
            EmbroideryCommand(CommandType.END),
        ],
        metadata={"object_count": 1},
    )


def test_roundtrip_serializacao():
    p = _pattern_min()
    d = p.to_dict()
    p2 = EmbroideryPattern.from_dict(d)
    assert p2.width_mm == p.width_mm
    assert p2.height_mm == p.height_mm
    assert len(p2.objects) == 1
    assert p2.objects[0].geometry.area == pytest.approx(100.0)
    assert [c.type for c in p2.commands][-1] == CommandType.END
    assert p2.palette[0].hex == "#112233"


def test_schema_version_presente():
    d = _pattern_min().to_dict()
    assert d["schema_version"] == PATTERN_SCHEMA_VERSION
    assert d["coordinate_system"]["units"] == "mm"


def test_schema_rejeita_versao_futura():
    d = _pattern_min().to_dict()
    d["schema_version"] = PATTERN_SCHEMA_VERSION + 5
    with pytest.raises(SchemaError):
        validar_schema(d)


def test_schema_rejeita_campos_ausentes():
    with pytest.raises(SchemaError):
        validar_schema({"schema_version": 1})


def test_plan_roundtrip():
    plan = EmbroideryPlan(
        objects=[PlanItem(1, "running_experimental", {"running_target_length_mm": 2.2})],
        resolved_parameters={"min_feature_mm": 1.0},
    )
    p2 = EmbroideryPlan.from_dict(plan.to_dict())
    assert p2.objects[0].strategy == "running_experimental"
    assert p2.resolved_parameters["min_feature_mm"] == 1.0
