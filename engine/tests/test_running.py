import pytest

from embroidery.geometry import StitchPoint
from embroidery.running import eh_fechada, subdividir


def _xs(pts):
    return [round(p.x_mm, 6) for p in pts]


def test_golden_linha_10mm_passo_2mm():
    pts = subdividir([StitchPoint(0, 0), StitchPoint(10, 0)], target_length_mm=2.0)
    assert _xs(pts) == [0, 2, 4, 6, 8, 10]


def test_preserva_inicio_e_fim():
    pts = subdividir([StitchPoint(1, 1), StitchPoint(9, 1)], 3.0)
    assert pts[0].as_tuple() == (1.0, 1.0)
    assert pts[-1].as_tuple() == (9.0, 1.0)


def test_linha_curta_vira_dois_pontos():
    pts = subdividir([StitchPoint(0, 0), StitchPoint(0.3, 0)], 2.0, min_length_mm=0.8)
    assert len(pts) == 2


def test_segmentos_de_comprimento_zero():
    pts = subdividir(
        [StitchPoint(0, 0), StitchPoint(0, 0), StitchPoint(4, 0), StitchPoint(4, 0)], 2.0
    )
    assert _xs(pts) == [0, 2, 4]


def test_polyline_com_muitos_pontos_curva():
    linha = [StitchPoint(i * 0.5, (i % 2) * 0.1) for i in range(60)]  # ~30 mm serrilhado
    pts = subdividir(linha, 2.0)
    comp = sum(pts[i].distance_to(pts[i + 1]) for i in range(len(pts) - 1))
    assert comp == pytest.approx(sum(linha[i].distance_to(linha[i + 1]) for i in range(len(linha) - 1)), rel=0.05)


def test_loop_fechado_sem_microstitch_no_fechamento():
    # Fase 5: path fechado NAO repete o ponto inicial se isso criar microstitch.
    # O gap final (ultimo -> primeiro) deve ser um ponto normal, nao ~0.
    quad = [StitchPoint(0, 0), StitchPoint(10, 0), StitchPoint(10, 10), StitchPoint(0, 10), StitchPoint(0, 0)]
    assert eh_fechada(quad)
    pts = subdividir(quad, 3.0)
    gap = pts[0].distance_to(pts[-1])
    assert 0.05 < gap <= 5.0


def test_target_invalido():
    with pytest.raises(ValueError):
        subdividir([StitchPoint(0, 0), StitchPoint(5, 0)], 0.0)
