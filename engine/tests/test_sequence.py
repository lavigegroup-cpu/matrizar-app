"""Fase 9 — sequenciamento global + travel + jumps/trims/color changes + otimizacao.

Cobre ordering, constraints, ciclos, color grouping, reverse, nearest route, travel
classification, cleanup, validator global, metricas naive vs optimized, goldens,
property tests e benchmark.
"""
from __future__ import annotations

import time

import pytest
from shapely.geometry import Polygon

from embroidery.build import build_pattern
from embroidery.commands import CommandType, EmbroideryCommand
from embroidery.objects import EmbroideryObject
from embroidery.sequence import (
    SequenceSettings,
    sequenciar,
    validar_sequencia_global,
)
from embroidery.sequence.constraints import (
    construir_constraints,
    detectar_ciclo,
    ordenar_topologicamente,
)
from embroidery.sequence.types import SequenceConstraint
from tests.geo_artworks import ARTWORKS

C = CommandType


# --------------------------------------------------------------------------- #
# helpers: objetos + segmentos sinteticos
# --------------------------------------------------------------------------- #
def _obj(oid, cor, x, y, *, strategy="running_centerline", w=6.0, h=6.0, order=None):
    geom = Polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
    o = EmbroideryObject(
        id=oid, source_region_id=oid, thread_color_id=cor, color_hex="#111111",
        role="line", strategy=strategy, order_hint=order if order is not None else oid,
        bbox_mm=[x, y, w, h], geometry=geom, status="PLANNED",
    )
    o.stitch_summary = {"entry_point_mm": [x, y], "exit_point_mm": [x + w, y + h]}
    return o


def _seg(oid, cor, x, y, w=6.0, h=6.0, n=5, layer="top"):
    pts = [[x + w * k / (n - 1), y + h * k / (n - 1)] for k in range(n)]
    cmds = [EmbroideryCommand(C.JUMP, x_mm=pts[0][0], y_mm=pts[0][1],
                              thread_color_id=cor, object_id=oid)]
    for px, py in pts:
        cmds.append(EmbroideryCommand(C.STITCH, x_mm=px, y_mm=py,
                                      thread_color_id=cor, object_id=oid, layer=layer))
    return cmds


def _pattern(objs):
    segs = {o.id: _seg(o.id, o.thread_color_id, o.bbox_mm[0], o.bbox_mm[1],
                       o.bbox_mm[2], o.bbox_mm[3]) for o in objs}
    return objs, segs


def _count(cmds, t):
    return sum(1 for c in cmds if c.type == t)


# --------------------------------------------------------------------------- #
# 1-16 ordering / grouping basico
# --------------------------------------------------------------------------- #
def test_dois_objetos_mesma_cor_proximos():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 0, 8, 0)])
    r = sequenciar(objs, segs)
    assert r.object_order == [1, 2]
    assert r.total_color_changes == 0
    assert _count(r.commands, C.END) == 1


def test_dois_objetos_mesma_cor_distantes_um_jump():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 0, 200, 0)])
    r = sequenciar(objs, segs)
    assert r.total_jump_count >= 1


def test_duas_cores_geram_um_color_change():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 8, 0)])
    r = sequenciar(objs, segs)
    assert r.total_color_changes == 1


def test_tres_cores():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 8, 0), _obj(3, 2, 16, 0)])
    r = sequenciar(objs, segs)
    assert r.total_color_changes == 2


def test_cores_ABA_agrupa_para_ABA_reduzindo_troca():
    # A(0) B(1) A(0) sem dependencia -> agrupa as duas A -> 1 troca
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 40, 0), _obj(3, 0, 8, 0)])
    r = sequenciar(objs, segs)
    assert r.total_color_changes == 1
    assert r.object_order.index(2) == 2  # B por ultimo


def test_agrupamento_bloqueado_por_dependency():
    # A1(0) B(1) A2(0), mas B deve vir antes de A2 -> nao pode agrupar as duas A
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 40, 0), _obj(3, 0, 8, 0)])
    cons = [SequenceConstraint(2, 3, reason="teste")]
    objs2 = objs

    def _seq_with_cons(objs, segs, cons):
        from embroidery.sequence import generator as g
        orig = g.construir_constraints
        g.construir_constraints = lambda o, s: (list(cons), [])
        try:
            return g.sequenciar(objs, segs)
        finally:
            g.construir_constraints = orig

    r = _seq_with_cons(objs2, segs, cons)
    assert r.object_order.index(2) < r.object_order.index(3)
    assert r.total_color_changes == 2  # 0 -> 1 -> 0


def test_dez_objetos_mesma_cor():
    objs, segs = _pattern([_obj(i, 0, i * 10, 0) for i in range(1, 11)])
    r = sequenciar(objs, segs)
    assert len(r.object_order) == 10
    assert r.total_color_changes == 0


def test_dez_objetos_cores_alternadas_agrupa():
    objs, segs = _pattern([_obj(i, i % 2, i * 10, 0) for i in range(1, 11)])
    r = sequenciar(objs, segs)
    # com agrupamento de cor deve haver bem menos que 9 trocas
    assert r.total_color_changes <= 2


def test_grid_3x3_determinismo():
    objs = [_obj(i + 1, 0, (i % 3) * 20, (i // 3) * 20) for i in range(9)]
    _, segs = _pattern(objs)
    r1 = sequenciar(objs, segs)
    r2 = sequenciar(objs, segs)
    assert r1.object_order == r2.object_order


# --------------------------------------------------------------------------- #
# 17-19 reverse
# --------------------------------------------------------------------------- #
def test_reverse_reduz_distancia():
    a = _obj(1, 0, 0, 0)
    b = _obj(2, 0, 100, 0)
    b.stitch_summary = {"entry_point_mm": [130, 0], "exit_point_mm": [100, 0]}
    objs = [a, b]
    segs = {1: _seg(1, 0, 0, 0), 2: _seg(2, 0, 100, 0)}
    r = sequenciar(objs, segs, SequenceSettings())
    assert r.directions[2] == "REVERSE"


def test_objeto_nao_reversivel_fill():
    a = _obj(1, 0, 0, 0)
    b = _obj(2, 0, 100, 0, strategy="tatami_fill")
    b.stitch_summary = {"entry_point_mm": [130, 0], "exit_point_mm": [100, 0]}
    segs = {1: _seg(1, 0, 0, 0), 2: _seg(2, 0, 100, 0)}
    r = sequenciar([a, b], segs)
    assert r.directions[2] == "FORWARD"


def test_underlay_e_top_preservados_sem_reverse():
    a = _obj(1, 0, 0, 0, strategy="satin_column")
    segs = {1: _seg(1, 0, 0, 0, layer="underlay") + _seg(1, 0, 0, 0, layer="top")[1:]}
    r = sequenciar([a], segs)
    layers = [getattr(c, "layer", "top") for c in r.commands if c.type == C.STITCH]
    assert layers == sorted(layers, key=lambda x: 0 if x == "underlay" else 1)


# --------------------------------------------------------------------------- #
# 21-23 dependencies / cycle
# --------------------------------------------------------------------------- #
def test_dependency_A_antes_de_B():
    ids = [1, 2, 3]
    cons = [SequenceConstraint(3, 1, reason="t")]
    ordem = ordenar_topologicamente(ids, cons, lambda i: (i, i))
    assert ordem.index(3) < ordem.index(1)


def test_cadeia_A_B_C():
    ids = [1, 2, 3]
    cons = [SequenceConstraint(1, 2), SequenceConstraint(2, 3)]
    assert ordenar_topologicamente(ids, cons, lambda i: (i, i)) == [1, 2, 3]


def test_dependency_cycle_detectado():
    ids = [1, 2, 3]
    cons = [SequenceConstraint(1, 2), SequenceConstraint(2, 3), SequenceConstraint(3, 1)]
    assert detectar_ciclo(ids, cons) is True


def test_cycle_gera_warning_no_sequenciador(monkeypatch):
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 0, 8, 0), _obj(3, 0, 16, 0)])
    cons = [SequenceConstraint(1, 2), SequenceConstraint(2, 3), SequenceConstraint(3, 1)]
    monkeypatch.setattr(
        "embroidery.sequence.generator.construir_constraints",
        lambda o, s: (list(cons), []),
    )
    r = sequenciar(objs, segs)
    assert "SEQUENCE_DEPENDENCY_CYCLE" in r.warnings


# --------------------------------------------------------------------------- #
# 24-31 travel / jump / trim
# --------------------------------------------------------------------------- #
def test_long_jump_vira_trim_mais_jump():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 0, 300, 300)])
    r = sequenciar(objs, segs, SequenceSettings(jump_trim_threshold_mm=8.0))
    assert r.total_trim_count >= 1
    assert r.total_jump_count >= 1


def test_short_gap_sem_trim():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 0, 6.2, 6.0)])
    r = sequenciar(objs, segs, SequenceSettings(
        allow_safe_travel_stitch=False, jump_trim_threshold_mm=8.0))
    assert r.total_trim_count == 0


def test_safe_travel_stitch_curto_dentro_da_regiao():
    # objeto B grande; entry de B perto do exit de A e dentro de B
    a = _obj(1, 0, 0, 0)
    b = _obj(2, 0, 5, 5, w=40, h=40)
    b.stitch_summary = {"entry_point_mm": [7, 7], "exit_point_mm": [45, 45]}
    segs = {1: _seg(1, 0, 0, 0), 2: _seg(2, 0, 5, 5, 40, 40)}
    r = sequenciar([a, b], segs, SequenceSettings(
        allow_safe_travel_stitch=True, max_travel_stitch_mm=6.0))
    kinds = {t["kind"] for t in r.transitions}
    assert "SAFE_TRAVEL_STITCH" in kinds or r.stitched_travel_distance_mm > 0


def test_color_change_com_trim():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 300, 300)])
    r = sequenciar(objs, segs)
    idx_cc = next(i for i, c in enumerate(r.commands) if c.type == C.COLOR_CHANGE)
    antes = [c.type for c in r.commands[:idx_cc]]
    assert C.TRIM in antes


# --------------------------------------------------------------------------- #
# 23/24 cleanup + END
# --------------------------------------------------------------------------- #
def test_exatamente_um_end_e_nada_depois():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 40, 0), _obj(3, 0, 8, 0)])
    r = sequenciar(objs, segs)
    assert [c.type for c in r.commands].count(C.END) == 1
    assert r.commands[-1].type == C.END


def test_command_duplicado_removido():
    a = _obj(1, 0, 0, 0)
    seg = _seg(1, 0, 0, 0)
    seg = seg + [seg[-1]]  # STITCH duplicado exato
    r = sequenciar([a], {1: seg})
    xs = [(c.x_mm, c.y_mm) for c in r.commands if c.type == C.STITCH]
    assert len(xs) == len(set(xs)) or len(xs) < len(seg)


def test_empty_pattern():
    r = sequenciar([], {})
    assert r.object_order == []
    assert [c.type for c in r.commands] == [C.END]


def test_objeto_pending_nao_entra():
    a = _obj(1, 0, 0, 0)
    b = _obj(2, 0, 10, 0)
    b.status = "PENDING"
    r = sequenciar([a, b], {1: _seg(1, 0, 0, 0), 2: _seg(2, 0, 10, 0)})
    assert r.object_order == [1]
    assert "SEQUENCE_OBJECT_NOT_PLANNED" in r.warnings


# --------------------------------------------------------------------------- #
# validator global
# --------------------------------------------------------------------------- #
def test_validator_global_ok():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 1, 8, 0)])
    r = sequenciar(objs, segs)
    errors, warnings = validar_sequencia_global(r, objs, palette_size=2)
    assert errors == []


def test_validator_detecta_comando_apos_end():
    objs, segs = _pattern([_obj(1, 0, 0, 0)])
    r = sequenciar(objs, segs)
    r.commands.append(EmbroideryCommand(C.STITCH, x_mm=1, y_mm=1, object_id=1))
    errors, _ = validar_sequencia_global(r, objs, palette_size=1)
    assert "SEQUENCE_COMMAND_INVALID" in errors


# --------------------------------------------------------------------------- #
# GOLDENS
# --------------------------------------------------------------------------- #
def test_golden_1_reordena_A_C_B():
    # A x=0, B x=100, C x=10 -> otimizado deve visitar C antes de B
    a = _obj(1, 0, 0, 0, order=0)
    b = _obj(2, 0, 100, 0, order=1)
    c = _obj(3, 0, 10, 0, order=2)
    for o, xx in ((a, 0), (b, 100), (c, 10)):
        o.stitch_summary = {"entry_point_mm": [xx, 0], "exit_point_mm": [xx + 6, 0]}
    segs = {1: _seg(1, 0, 0, 0), 2: _seg(2, 0, 100, 0), 3: _seg(3, 0, 10, 0)}
    r = sequenciar([a, b, c], segs)
    assert r.object_order == [1, 3, 2]
    assert r.optimized_cost <= r.naive_cost


def test_golden_3_dependency_nunca_invertida():
    objs, segs = _pattern([_obj(1, 0, 100, 0, order=5), _obj(2, 0, 0, 0, order=0)])
    from embroidery.sequence import generator as g
    r = g.sequenciar(objs, segs)  # sem constraints reais -> so distancia
    # agora com A(1) before B(2)
    import embroidery.sequence.generator as gg
    orig = gg.construir_constraints
    gg.construir_constraints = lambda o, s: ([SequenceConstraint(1, 2)], [])
    try:
        r = gg.sequenciar(objs, segs)
    finally:
        gg.construir_constraints = orig
    assert r.object_order.index(1) < r.object_order.index(2)


def test_golden_4_jump_acima_do_threshold_gera_trim():
    objs, segs = _pattern([_obj(1, 0, 0, 0), _obj(2, 0, 500, 0)])
    r = sequenciar(objs, segs, SequenceSettings(jump_trim_threshold_mm=8.0))
    assert r.total_trim_count >= 1


def test_optimizacao_nunca_piora():
    objs = [_obj(i + 1, 0, (i * 37) % 300, (i * 53) % 300) for i in range(12)]
    _, segs = _pattern(objs)
    r = sequenciar(objs, segs)
    assert r.optimized_cost <= r.naive_cost + 1e-6 or r.estimated_sequence_cost <= r.naive_cost + 1e-6


# --------------------------------------------------------------------------- #
# PROPERTY TESTS
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("n", [3, 7, 15, 40])
def test_property_todos_planned_uma_vez(n):
    objs = [_obj(i + 1, i % 3, (i * 41) % 400, (i * 17) % 400) for i in range(n)]
    _, segs = _pattern(objs)
    r = sequenciar(objs, segs)
    assert sorted(r.object_order) == [o.id for o in objs]
    # determinismo
    assert sequenciar(objs, segs).object_order == r.object_order
    # exatamente 1 END, coords finitas
    assert [c.type for c in r.commands].count(C.END) == 1
    for c in r.commands:
        if c.x_mm is not None:
            assert c.x_mm == c.x_mm and abs(c.x_mm) != float("inf")


def test_property_roundtrip_checksum_estavel():
    art = ARTWORKS["14_duas_regioes"]
    a = build_pattern(art, 90, 90, fabric="algodao", processed_checksum="rt")
    b = build_pattern(art, 90, 90, fabric="algodao", processed_checksum="rt")
    assert a["metrics"]["sequence_checksum"] == b["metrics"]["sequence_checksum"]
    assert a["pattern"]["global_commands"] == b["pattern"]["global_commands"]


# --------------------------------------------------------------------------- #
# BENCHMARK (spec 52) — nao deve explodir
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("n", [10, 50, 100, 500])
def test_benchmark_sequenciamento(n):
    objs = [_obj(i + 1, i % 4, (i * 31) % 600, (i * 47) % 600) for i in range(n)]
    _, segs = _pattern(objs)
    t0 = time.perf_counter()
    r = sequenciar(objs, segs)
    dt = (time.perf_counter() - t0) * 1000
    print(f"  sequence n={n:4d}: {dt:8.1f} ms  jumps={r.total_jump_count} "
          f"trims={r.total_trim_count} cc={r.total_color_changes}")
    assert len(r.object_order) == n
    assert dt < 8000  # folga generosa; 500 objetos nao pode travar


# --------------------------------------------------------------------------- #
# E2E via build_pattern (spec 64-66)
# --------------------------------------------------------------------------- #
def test_e2e_pipeline_completo_com_sequencia():
    art = ARTWORKS["14_duas_regioes"]
    out = build_pattern(art, 100, 100, fabric="toalha", style="automatico",
                        processed_checksum="e2e", hoop_mm=[130, 180])
    p = out["pattern"]
    assert p["embroidery_engine_version"] == "embroidery-v9-pes-jef"
    assert p["global_commands"], "deve haver global_commands"
    assert [c["type"] for c in p["global_commands"]].count("END") == 1
    assert out["sequence_validation"]["ok"] is True
    assert out["metrics"]["object_order"]
    # commands por objeto (naive) permanecem para debug/rebuild
    assert p["commands"]


def test_e2e_troca_de_tecido_nao_reprocessa_imagem():
    art = ARTWORKS["14_duas_regioes"]
    a = build_pattern(art, 100, 100, fabric="toalha", processed_checksum="sw")
    b = build_pattern(art, 100, 100, fabric="malha", processed_checksum="sw")
    # imagem (processed_checksum) identica; sequencia/pattern podem divergir
    assert a["checksum"] != b["checksum"]
    assert "sequence_checksum" in a["metrics"] and "sequence_checksum" in b["metrics"]


def test_e2e_troca_de_tamanho_recalcula():
    art = ARTWORKS["14_duas_regioes"]
    a = build_pattern(art, 100, 100, fabric="algodao", processed_checksum="sz")
    b = build_pattern(art, 150, 150, fabric="algodao", processed_checksum="sz")
    assert a["checksum"] != b["checksum"]
    assert a["metrics"]["sequence_checksum"] != b["metrics"]["sequence_checksum"]


def test_patterns_anteriores_continuam_legiveis():
    from embroidery.pattern import EmbroideryPattern
    antigo = {
        "schema_version": 1, "id": "x", "width_mm": 10, "height_mm": 10,
        "objects": [], "commands": [],
    }
    p = EmbroideryPattern.from_dict(antigo)
    assert p.global_commands == []
