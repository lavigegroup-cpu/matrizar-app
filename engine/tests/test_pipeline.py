import base64
import io

import pytest
from PIL import Image

from pipeline.run import processar
from pipeline.settings import get_settings
from tests.conftest import carregar_bytes
from tests.make_fixtures import TODAS

FIXTURES = [
    "01_texto_preto.png", "02_nome_cursivo.png", "03_flor_3_cores.png", "04_coracao.png",
    "05_logo_2_cores.png", "06_logo_ilhas.png", "07_desenho_infantil.png",
    "08_transparencia.png", "09_arte_fundo_branco.png", "10_foto_complexa.png",
]


def _png_ok(b64: str) -> tuple[int, int]:
    img = Image.open(io.BytesIO(base64.b64decode(b64)))
    img.load()
    assert img.format == "PNG"
    return img.size


@pytest.mark.parametrize("nome", FIXTURES)
def test_pipeline_completa_por_fixture(nome):
    r = processar(carregar_bytes(nome))

    # contrato basico
    for chave in (
        "engine_version", "input_checksum", "analysis", "complexity",
        "processed", "preview", "regions_preview", "palette", "regions",
        "background_removed", "simplification_level", "processing_metadata",
    ):
        assert chave in r, chave

    assert r["engine_version"] == "image-v1"
    assert r["complexity"] in ("simple", "medium", "complex", "photo_like")

    s = get_settings()
    pw, ph = _png_ok(r["processed"]["png_base64"])
    assert max(pw, ph) <= s.max_dim
    assert (r["processed"]["width"], r["processed"]["height"]) == (pw, ph)
    _png_ok(r["preview"]["png_base64"])
    _png_ok(r["regions_preview"]["png_base64"])

    assert 1 <= len(r["palette"]) <= 16
    assert r["selected_colors"] == len(r["palette"])
    assert len(r["regions"]) >= 1
    for reg in r["regions"]:
        assert set(reg) >= {"id", "color", "area", "bounding_box", "polygon", "suggested_role"}
        assert reg["suggested_role"] in ("line", "narrow_region", "filled_region", "unknown")
        assert reg["color"].startswith("#") and len(reg["color"]) == 7


def test_idempotencia_mesmo_checksum_e_paleta():
    data = carregar_bytes("05_logo_2_cores.png")
    r1 = processar(data)
    r2 = processar(data)
    assert r1["input_checksum"] == r2["input_checksum"]
    assert r1["palette"] == r2["palette"]
    assert r1["complexity"] == r2["complexity"]
    assert len(r1["regions"]) == len(r2["regions"])


def test_remocao_de_fundo_forcada_e_desligada():
    data = carregar_bytes("09_arte_fundo_branco.png")
    com = processar(data, remove_background=True)
    sem = processar(data, remove_background=False)
    assert com["background_removed"] is True
    assert sem["background_removed"] is False


def test_reducao_de_cores_respeita_pedido():
    data = carregar_bytes("07_desenho_infantil.png")
    r = processar(data, target_colors=3)
    assert len(r["palette"]) <= 3


def test_arquivo_grande_demais():
    with pytest.raises(ValueError):
        processar(b"x" * (11 * 1024 * 1024))


def test_imagem_invalida():
    with pytest.raises(ValueError):
        processar(b"PNG\x00 lixo aqui " * 8)


def test_debug_gera_artefatos():
    r = processar(carregar_bytes("03_flor_3_cores.png"), debug=True)
    assert set(r["debug_artifacts"]) >= {
        "01_original", "02_normalized", "03_background", "04_quantized", "07_processed",
    }


def test_todas_as_fixtures_existem():
    assert len(TODAS) == 10
