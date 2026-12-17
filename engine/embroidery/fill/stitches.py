"""Distribuicao de pontos ao longo de um segmento de scanline (1D, no eixo X do frame)."""
from __future__ import annotations


def distribuir(
    x0: float,
    x1: float,
    y: float,
    target_len: float,
    min_len: float,
    max_len: float,
    start_offset: float = 0.0,
) -> list[tuple[float, float]]:
    """Pontos (x, y) de x0 a x1, ~uniformes, sem microstitch. Inclui inicio e fim uteis.

    `start_offset` desloca o primeiro passo (stagger) sem sair do segmento.
    """
    comp = x1 - x0
    if comp <= min_len:
        return [(x0, y), (x1, y)] if comp > 1e-9 else [(x0, y)]

    pts: list[float] = [x0]
    # primeiro passo pode ser encurtado pelo stagger, nunca abaixo de min_len
    primeiro = target_len - (start_offset % target_len)
    if primeiro < min_len:
        primeiro += target_len
    x = x0 + min(primeiro, comp)
    while x < x1 - min_len * 0.5:
        pts.append(x)
        x += target_len
    if x1 - pts[-1] < min_len and len(pts) >= 2:
        pts.pop()
    pts.append(x1)

    # quebra passos que ficaram acima de max_len
    saida = [pts[0]]
    for i in range(1, len(pts)):
        a, b = saida[-1], pts[i]
        d = b - a
        if d > max_len:
            n = int(d / max_len) + 1
            for k in range(1, n):
                saida.append(a + d * k / n)
        saida.append(b)

    return [(v, y) for v in saida]
