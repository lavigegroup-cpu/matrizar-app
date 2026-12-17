import math

import pytest

from embroidery.running import RunningSettings, RunningStitchRequest, generate_running
from embroidery.running.closed_path import escolher_seam, preparar_fechado
from embroidery.running.types import SeamStrategy


def _circulo(r=12, n=64):
    p = [[r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)] for i in range(n)]
    p.append(list(p[0]))
    return p


def _quad():
    return [[0, 0], [20, 0], [20, 20], [0, 20], [0, 0]]


def test_seam_deterministico_e_reproduzivel():
    a = escolher_seam(_circulo(), SeamStrategy.LOW_CURVATURE)
    b = escolher_seam(_circulo(), SeamStrategy.LOW_CURVATURE)
    assert a == b


def test_seam_leftmost():
    idx, nome = escolher_seam(_quad(), SeamStrategy.LEFTMOST)
    assert nome == "leftmost"
    corpo = _quad()[:-1]
    assert corpo[idx][0] == min(p[0] for p in corpo)


def test_seam_path_start():
    idx, nome = escolher_seam(_quad(), SeamStrategy.PATH_START)
    assert idx == 0 and nome == "path_start"


def test_preparar_fechado_rotaciona_para_seam():
    anel, idx, nome = preparar_fechado(_quad(), SeamStrategy.LEFTMOST)
    assert anel[0] == anel[-1]  # continua fechado
    assert len(anel) == len(_quad())


def test_circulo_fechado_gera_pontos_sem_microstitch():
    r = generate_running(
        RunningStitchRequest(
            path_mm=_circulo(),
            closed=True,
            settings=RunningSettings(target_stitch_length_mm=2.0, min_stitch_length_mm=0.8),
        )
    )
    assert r.closed
    assert r.stitch_count >= 8
    # o "gap" de fechamento (ultimo -> primeiro) e um ponto normal, nao ~0
    gap = r.points[-1].distance_to(r.points[0])
    assert 0.8 <= gap <= 4.0
    # sem repeticao exata do ponto inicial
    assert gap > 1e-3


def test_quadrado_fechado_preserva_os_quatro_cantos():
    r = generate_running(
        RunningStitchRequest(path_mm=_quad(), closed=True, settings=RunningSettings(target_stitch_length_mm=3.0))
    )
    cantos_alvo = [(0, 0), (20, 0), (20, 20), (0, 20)]
    for cx, cy in cantos_alvo:
        assert any(abs(p.x_mm - cx) < 0.2 and abs(p.y_mm - cy) < 0.2 for p in r.points), (cx, cy)


def test_seam_salvo_no_resultado():
    r = generate_running(
        RunningStitchRequest(path_mm=_circulo(), closed=True, settings=RunningSettings())
    )
    assert r.seam_index is not None
    assert r.seam_strategy == "low_curvature"
