from pipeline.analyze import analisar, classificar
from pipeline.image_processing import load, normalize
from tests.conftest import carregar_bytes


def _analise(nome: str):
    rgba0 = load(carregar_bytes(nome))
    return analisar(rgba0, normalize(rgba0))


def test_texto_fundo_branco_e_simples():
    a = _analise("01_texto_preto.png")
    assert a.has_background is True
    assert classificar(a) in ("simple", "medium")


def test_transparencia_detectada():
    a = _analise("08_transparencia.png")
    assert a.has_transparency is True
    assert a.has_background is True


def test_foto_complexa_classifica_alto():
    a = _analise("10_foto_complexa.png")
    assert a.detected_colors >= 10
    assert classificar(a) in ("complex", "photo_like")


def test_flor_tres_cores():
    a = _analise("03_flor_3_cores.png")
    assert 3 <= a.detected_colors <= 6
    assert classificar(a) in ("simple", "medium")


def test_dimensoes_originais_preservadas():
    a = _analise("09_arte_fundo_branco.png")
    assert (a.original_width, a.original_height) == (300, 220)
    assert abs(a.aspect_ratio - 300 / 220) < 0.01
