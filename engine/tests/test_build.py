import pytest

from embroidery.build import build_pattern
from embroidery.pattern import EmbroideryPattern
from embroidery.validator import validar_pattern
from embroidery.version import EMBROIDERY_ENGINE_VERSION
from tests.geo_artworks import ARTWORKS

NOMES = sorted(ARTWORKS)


def _build(nome, w_mm=80.0, **kw):
    art = ARTWORKS[nome]
    h_mm = w_mm * art["height_px"] / art["width_px"]
    return build_pattern(
        art, w_mm, h_mm, fabric="algodao", style="automatico",
        processed_checksum="geo:" + nome, **kw
    )


@pytest.mark.parametrize("nome", NOMES)
def test_build_por_fixture(nome):
    out = _build(nome)
    for k in ("pattern", "plan", "validation", "metrics", "checksum", "tech_preview_png_base64"):
        assert k in out
    p = out["pattern"]
    assert p["schema_version"] == 1
    assert p["embroidery_engine_version"] == EMBROIDERY_ENGINE_VERSION
    assert p["width_mm"] == pytest.approx(80.0, abs=1e-6)
    assert p["coordinate_system"]["origin"] == "top-left"
    assert len(p["objects"]) >= 1
    # serializa -> desserializa -> revalida
    p2 = EmbroideryPattern.from_dict(p)
    assert validar_pattern(p2).ok
    assert out["validation"]["ok"]


def test_holes_preservados_O_A_B_anel():
    for nome, minimo in [("04_anel", 1), ("08_letra_O", 1), ("09_letra_A", 1), ("10_letra_B", 2)]:
        out = _build(nome)
        total_holes = sum(o["analysis"]["hole_count"] for o in out["pattern"]["objects"])
        assert total_holes >= minimo, nome


def test_linhas_geram_running_experimental():
    out = _build("01_linha_reta")
    assert out["metrics"]["line_candidate_count"] >= 1
    assert out["metrics"]["running_stitch_count"] > 0
    tipos = [c["type"] for c in out["pattern"]["commands"]]
    assert "STITCH" in tipos and tipos[-1] == "END"


def test_regiao_grande_recebe_tatami_fill():
    # Fase 6: FILLED_REGION -> tatami_fill (PLANNED, com comandos)
    out = _build("05_quadrado")
    assert out["metrics"]["filled_region_count"] == 1
    assert out["metrics"]["fill_object_count"] == 1
    obj = out["pattern"]["objects"][0]
    assert obj["strategy"] == "tatami_fill"
    assert obj["status"] == "PLANNED"
    assert "PLANNING_PENDING" not in obj["warnings"]
    ss = obj["stitch_summary"]
    assert ss["row_count"] >= 3 and ss["stitch_count"] >= 6
    assert out["metrics"]["fill_row_count"] >= 3
    assert out["metrics"]["physical_validation_pending"] is True
    # quadrado sozinho, so fill -> pode ficar pronto p/ exportar (sem narrow pendente)
    assert out["metrics"]["ready_for_export"] is True
    assert out["validation"]["ok"] is True


def test_linha_e_planned_e_gera_running_profissional():
    out = _build("01_linha_reta")
    obj = out["pattern"]["objects"][0]
    assert obj["status"] == "PLANNED"
    assert obj["strategy"] == "running_centerline"
    ss = obj["stitch_summary"]
    assert ss["stitch_count"] >= 3
    assert ss["min_mm"] > 0 and ss["max_mm"] <= 7.0
    assert "PLANNING_PENDING" not in obj["warnings"]
    # metricas de running presentes
    for k in ("running_object_count", "running_path_length_mm", "avg_stitch_length_mm",
              "sharp_corner_count", "adaptive_points_added", "closed_path_count"):
        assert k in out["metrics"]


def test_too_small_e_skipped():
    out = _build("15_elemento_minusculo")
    st = {o["status"] for o in out["pattern"]["objects"]}
    assert "SKIPPED" in st


def test_narrow_region_recebe_satin_column():
    # Fase 7: NARROW_REGION com centerline -> satin_column PLANNED
    out = _build("06_retangulo_estreito")
    obj = out["pattern"]["objects"][0]
    assert obj["analysis"]["classification"] == "NARROW_REGION"
    assert obj["strategy"] == "satin_column"
    assert obj["status"] == "PLANNED"
    ss = obj["stitch_summary"]
    assert ss["pair_count"] >= 10 and ss["stitch_count"] >= 20
    assert ss["width_avg_mm"] > 0
    m = out["metrics"]
    assert m["satin_object_count"] == 1
    for k in ("satin_stitch_count", "satin_pair_count", "satin_path_length_mm",
              "satin_split_count", "avg_satin_width_mm", "max_satin_width_mm"):
        assert k in m


def test_poligono_invalido_e_reparado_sem_erro():
    out = _build("19_poligono_invalido")
    obj = out["pattern"]["objects"][0]
    assert "GEOMETRY_REPAIRED" in obj["warnings"]
    assert out["validation"]["ok"]


def test_duas_regioes_mesma_cor_continuam_separadas():
    out = _build("14_duas_regioes")
    objs = out["pattern"]["objects"]
    assert len(objs) == 2
    assert objs[0]["thread_color_id"] == objs[1]["thread_color_id"]


def test_mudanca_de_tamanho_nao_precisa_de_imagem():
    a = _build("03_circulo", w_mm=80.0)
    b = _build("03_circulo", w_mm=120.0)
    assert a["pattern"]["width_mm"] == pytest.approx(80.0)
    assert b["pattern"]["width_mm"] == pytest.approx(120.0)
    assert a["checksum"] != b["checksum"]
    # area do objeto escala ~ (120/80)^2
    ra = a["pattern"]["objects"][0]["analysis"]["area_mm2"]
    rb = b["pattern"]["objects"][0]["analysis"]["area_mm2"]
    assert rb / ra == pytest.approx((120 / 80) ** 2, rel=0.05)


def test_mudanca_de_tecido_muda_parametros_nao_geometria():
    a = build_pattern(ARTWORKS["05_quadrado"], 80.0, 80.0, fabric="algodao", style="automatico",
                      processed_checksum="x")
    b = build_pattern(ARTWORKS["05_quadrado"], 80.0, 80.0, fabric="toalha", style="automatico",
                      processed_checksum="x",
                      fabric_preset={"min_feature_mm": 2.0, "density_min": 0.3, "density_max": 0.4})
    ga = a["pattern"]["objects"][0]["geometry"]
    gb = b["pattern"]["objects"][0]["geometry"]
    assert ga == gb  # mesma geometria
    assert a["checksum"] != b["checksum"]
    assert b["metrics"]["resolved_parameters"]["min_feature_mm"] == 2.0


def test_idempotencia():
    a = _build("11_coracao")
    b = _build("11_coracao")
    assert a["checksum"] == b["checksum"]
    assert a["metrics"]["object_count"] == b["metrics"]["object_count"]
    assert a["pattern"]["objects"][0]["analysis"]["area_mm2"] == b["pattern"]["objects"][0]["analysis"]["area_mm2"]


def test_hoop_validation():
    cabe = _build("05_quadrado", w_mm=80.0, hoop_mm=(130, 180))
    nao = _build("05_quadrado", w_mm=170.0, hoop_mm=(130, 180))
    assert cabe["hoop"]["fits"] is True
    assert nao["hoop"]["fits"] is False


def test_dimensoes_invalidas_erro():
    with pytest.raises(ValueError):
        build_pattern(ARTWORKS["03_circulo"], 0.0, 10.0)


def test_metricas_completas():
    out = _build("12_estrela")
    m = out["metrics"]
    for k in (
        "object_count", "line_candidate_count", "narrow_region_count", "filled_region_count",
        "too_small_count", "unknown_count", "command_count", "running_stitch_count",
        "warning_count", "build_ms",
    ):
        assert k in m
