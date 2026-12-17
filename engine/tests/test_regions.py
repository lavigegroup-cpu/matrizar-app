import numpy as np

from pipeline.segmentation import componentes_por_cor, contar_buracos
from pipeline.regions import limpar_ilhas, montar_artwork
from pipeline.vectorization import (
    complexidade_forma,
    contorno_externo,
    poligono_valido,
    simplificar,
)


def test_componentes_por_cor_separa_ilhas():
    labels = np.zeros((20, 40), dtype=np.int32)
    labels[5:15, 2:12] = 0
    labels[5:15, 25:35] = 1
    comp, info = componentes_por_cor(labels)
    assert len(info) >= 2


def test_contar_buracos_anel():
    mask = np.zeros((40, 40), dtype=bool)
    mask[5:35, 5:35] = True
    mask[15:25, 15:25] = False  # buraco
    assert contar_buracos(mask) == 1


def test_limpar_ilhas_remove_pequenas():
    labels = np.zeros((60, 60), dtype=np.int32)
    labels[10:50, 10:50] = 1        # regiao grande
    labels[2:4, 2:4] = 2           # ilha minuscula
    novo, removidas = limpar_ilhas(labels, area_min=50)
    assert removidas >= 1
    assert 2 not in np.unique(novo)


def test_limpar_ilhas_preserva_grandes():
    labels = np.zeros((60, 60), dtype=np.int32)
    labels[10:50, 10:50] = 1
    novo, removidas = limpar_ilhas(labels, area_min=50)
    assert removidas == 0
    assert (novo == 1).sum() == (labels == 1).sum()


def test_contorno_e_poligono_de_quadrado():
    mask = np.zeros((50, 50), dtype=bool)
    mask[10:40, 10:40] = True
    pts = contorno_externo(mask)
    poly = simplificar(pts, "recomendada")
    assert poligono_valido(poly)
    assert 4 <= len(poly) <= 9  # quadrado simplificado


def test_complexidade_circulo_menor_que_estrela():
    # circulo: perimetro pequeno para a area; recorte: perimetro grande
    circ = complexidade_forma(area=1000.0, perimetro=112.0)
    recorte = complexidade_forma(area=1000.0, perimetro=400.0)
    assert circ < recorte


def test_montar_artwork_papeis():
    labels = np.full((80, 120), -1, dtype=np.int32)
    labels[10:70, 10:110] = 0      # regiao preenchida
    labels[75:78, 5:115] = 1       # linha fina
    art = montar_artwork(
        np.zeros((80, 120, 4), np.uint8), labels, ["#111111", "#222222"], "recomendada", False
    )
    papeis = {r.suggested_role for r in art.regions}
    assert "filled_region" in papeis
    assert "line" in papeis
    assert art.regions[0].area >= art.regions[-1].area  # ordenado por area
