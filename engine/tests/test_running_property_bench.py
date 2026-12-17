"""Testes de propriedade (geracao deterministica propria, sem Hypothesis) + benchmark."""
import math
import time

import pytest

from embroidery.running import RunningSettings, RunningStitchRequest, generate_running
from embroidery.running.validation import _dist_ponto_segmento


def _path_pseudo(seed: int, n: int) -> list[list[float]]:
    """Caminho deterministico a partir de uma semente (LCG simples)."""
    s = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    pts = [[0.0, 0.0]]
    x = y = 0.0
    for _ in range(n - 1):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        ang = (s / 0x7FFFFFFF) * 2 * math.pi
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        passo = 1.0 + (s / 0x7FFFFFFF) * 4.0
        x += passo * math.cos(ang)
        y += passo * math.sin(ang)
        pts.append([x, y])
    return pts


@pytest.mark.parametrize("seed", range(12))
def test_propriedades_para_paths_arbitrarios(seed):
    path = _path_pseudo(seed + 1, 40)
    cfg = RunningSettings(target_stitch_length_mm=2.2, min_stitch_length_mm=0.8, max_stitch_length_mm=5.0)
    r = generate_running(RunningStitchRequest(path_mm=path, settings=cfg))

    assert r.stitch_count >= 2
    # 1) sem NaN
    for p in r.points:
        assert math.isfinite(p.x_mm) and math.isfinite(p.y_mm)
    # 2) todo ponto perto do path original
    for p in r.points:
        d = min(
            _dist_ponto_segmento((p.x_mm, p.y_mm), path[i], path[i + 1])
            for i in range(len(path) - 1)
        )
        assert d <= 2.0
    # 3) distancia entre pontos <= max (salvo warning explicito)
    for i in range(r.stitch_count - 1):
        d = r.points[i].distance_to(r.points[i + 1])
        assert d <= cfg.max_stitch_length_mm + 1e-6 or "STITCH_TOO_LONG" in r.warnings
    # 4) roundtrip
    d = r.to_dict()
    assert len(d["points"]) == r.stitch_count


def test_determinismo():
    path = _path_pseudo(7, 50)
    a = generate_running(RunningStitchRequest(path_mm=path, settings=RunningSettings()))
    b = generate_running(RunningStitchRequest(path_mm=path, settings=RunningSettings()))
    assert [p.to_dict() for p in a.points] == [p.to_dict() for p in b.points]


@pytest.mark.parametrize("n", [100, 1_000, 10_000])
def test_benchmark_escala(n, capsys):
    path = _path_pseudo(3, n)
    cfg = RunningSettings(target_stitch_length_mm=2.2)
    t0 = time.perf_counter()
    r = generate_running(RunningStitchRequest(path_mm=path, settings=cfg))
    ms = (time.perf_counter() - t0) * 1000
    with capsys.disabled():
        print(f"  running n={n:>6}: {ms:7.1f} ms  -> {r.stitch_count} pontos")
    # nao deve explodir: bem abaixo de 1s ate 10k pontos de origem
    assert ms < 1500
    assert r.stitch_count >= 2
