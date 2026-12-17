"""Split stitches para colunas satin largas."""
from __future__ import annotations

# padrao deterministico de posicao do split ao longo da largura (nao usa random)
_PADRAO = (0.45, 0.55)


def pontos_do_par(
    left: tuple[float, float],
    right: tuple[float, float],
    width_mm: float,
    par_idx: int,
    settings,
) -> tuple[list[tuple[float, float]], int]:
    """Retorna (pontos entre left e right, quantidade de splits inseridos).

    Sem split: [left, right]. Com split: [left, middle, right] (ou mais niveis se
    ainda exceder max_stitch_length_mm).
    """
    if not settings.split_enabled or width_mm <= settings.split_threshold_mm:
        return [left, right], 0

    # quantos pontos intermediarios para nenhum trecho passar do max
    alvo = settings.split_stitch_length_mm
    n_intervalos = max(2, int(width_mm / alvo) + 1)
    frac = _PADRAO[par_idx % len(_PADRAO)]
    pts: list[tuple[float, float]] = [left]
    for k in range(1, n_intervalos):
        # distribui com um leve desvio da posicao central alternando 45/55
        base = k / n_intervalos
        desloc = (frac - 0.5) * (1.0 / n_intervalos) if k == n_intervalos // 2 else 0.0
        t = min(0.98, max(0.02, base + desloc))
        pts.append((left[0] + (right[0] - left[0]) * t, left[1] + (right[1] - left[1]) * t))
    pts.append(right)
    return pts, len(pts) - 2
