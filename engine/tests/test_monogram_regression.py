"""Regressao do CASO REAL: monograma CG entrelacado (curvas serifadas sobrepostas).

Objetivo (nao e obrigatorio exportar):
 - se der pra interpretar com seguranca -> gera corretamente;
 - se nao der -> BLOQUEIA corretamente (nunca uma matriz evidentemente diferente).

Nao ajustar thresholds so pra este caso passar.
"""
import os

import pytest

from pipeline.run import processar
from embroidery.build import build_pattern

FIXT = os.path.join(os.path.dirname(__file__), "fixtures", "interlocking_monogram_cg.png")
pytestmark = pytest.mark.skipif(
    not os.path.exists(FIXT), reason="fixture do monograma ausente"
)


def _pipeline(width_mm):
    res = processar(open(FIXT, "rb").read())
    pa = res["processed_artwork"]
    bp = build_pattern(pa, float(width_mm), fabric="algodao", style="automatico",
                       processed_checksum=res["input_checksum"])
    return res, pa, bp


def test_segunda_cor_de_antialias_e_colapsada():
    res, pa, _ = _pipeline(60.0)
    # arte e preto sobre branco: nao pode sobrar uma 2a cor fantasma
    assert len(res["processed_artwork"]["palette"]) == 1
    assert res["processing_metadata"]["antialias_color_merged"] is True
    # sem a cor fantasma o glifo nao e partido em varios pedacos + slivers
    assert len(pa["regions"]) <= 2


def test_proporcao_preservada_escala_uniforme():
    _, _, bp = _pipeline(100.0)
    sm = bp["metrics"]["size_model"]
    assert sm["aspect_scale_delta"] <= 1e-4
    assert sm["preserve_aspect_ratio"] is True
    # arte ~0.78 de proporcao -> altura efetiva > largura
    assert bp["pattern"]["height_mm"] > bp["pattern"]["width_mm"]


def test_shape_fidelity_presente_e_gate_de_export():
    _, _, bp = _pipeline(100.0)
    m = bp["metrics"]
    sf = m["shape_fidelity"]
    for k in ("iou", "precision", "recall", "missing_region_count",
              "unexpected_coverage_frac", "min_iou"):
        assert k in sf
    # invariante central: so libera export de maquina se a fidelidade passar
    if m["ready_for_machine_export"]:
        assert sf["iou"] >= 0.75
        assert sf["missing_region_count"] == 0
        assert m["needs_geometry_review_count"] == 0
    else:
        # bloqueado -> tem que haver um motivo explicito
        assert (
            sf["status"] != "OK"
            or m["needs_geometry_review_count"] > 0
            or not m["ready_for_export"]
        )


def test_nao_ha_pendente_silencioso():
    _, _, bp = _pipeline(40.0)
    for o in bp["pattern"]["objects"]:
        # nada pode ficar "PENDING" cru: ou planejou, ou pulou, ou foi p/ revisao
        assert o["status"] in ("PLANNED", "SKIPPED", "NEEDS_GEOMETRY_REVIEW")


@pytest.mark.parametrize("w_mm", [30.0, 50.0, 70.0, 100.0])
def test_escala_nao_distorce_e_estrategia_muda_so_por_motivo_fisico(w_mm):
    _, _, bp = _pipeline(w_mm)
    m = bp["metrics"]
    sm = m["size_model"]
    assert sm["aspect_scale_delta"] <= 1e-4  # nunca anisotropico no fluxo normal
    # se virou fill onde poderia ser satin, a largura fisica do traco tem que
    # justificar (passou do limite duro de satin) OU a geometria e ramificada.
    for o in bp["pattern"]["objects"]:
        a = o["analysis"]
        if o.get("strategy") == "tatami_fill" and a["classification"] in (
            "FILLED_REGION", "TOO_COMPLEX"
        ):
            medw = a["median_width_mm"] or 0.0
            justificado = (
                medw > 9.0
                or a["centerline_branched"]
                or not a["centerline_mm"]
                or a["contour_complexity"] > 0.9
            )
            assert justificado, (
                f"w={w_mm} obj {o['id']} virou fill sem motivo fisico "
                f"(medw={medw}, branched={a['centerline_branched']})"
            )
