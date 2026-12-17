import numpy as np

from pipeline.color import (
    aplicar_paleta,
    contar_cores_aprox,
    paleta_sugerida,
    recomendar_cores,
    reduzir_cores,
)


def _tres_cores():
    a = np.zeros((60, 90, 4), dtype=np.uint8)
    a[:, :30, :3] = (200, 30, 30)
    a[:, 30:60, :3] = (30, 200, 30)
    a[:, 60:, :3] = (30, 30, 200)
    a[:, :, 3] = 255
    return a


def test_contar_cores_aprox():
    assert contar_cores_aprox(_tres_cores()) == 3


def test_reduz_para_n():
    labels, paleta, quant = reduzir_cores(_tres_cores(), 2)
    assert 1 <= len(paleta) <= 2
    assert labels.max() < 2
    assert quant.shape == (60, 90, 4)


def test_reduz_nunca_passa_do_detectado():
    labels, paleta, _ = reduzir_cores(_tres_cores(), 8)
    assert len(paleta) <= 3


def test_transparente_fica_menos_um():
    a = _tres_cores()
    a[:, :, 3] = 0
    a[10:20, 10:20, 3] = 255
    labels, _, _ = reduzir_cores(a, 3)
    assert (labels == -1).any()


def test_aplicar_paleta_roundtrip():
    a = _tres_cores()
    labels, paleta, _ = reduzir_cores(a, 3)
    rgba = aplicar_paleta(labels, paleta, a[:, :, 3])
    assert rgba.shape == a.shape
    assert rgba[:, :, 3].min() == 255


def test_paleta_sugerida_ordenada_e_menor():
    ops = paleta_sugerida(9)
    assert ops == sorted(ops)
    assert all(o < 9 for o in ops)


def test_recomendar_cores_limites():
    assert recomendar_cores(3, 0.2) == 3
    assert 3 <= recomendar_cores(12, 0.8) <= 12
