"""Ordenacao das carreiras, serpentina (alternancia), stagger e ligacao entre linhas.

Trabalha no FRAME DE PREENCHIMENTO (scanlines horizontais). Devolve uma lista de
operacoes ("stitch"/"jump", (x, y)) que o generator rotaciona de volta.
"""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon

from .clipping import segmentos_da_linha
from .scanlines import linhas_y
from .stitches import distribuir
from .travel import classificar, subdividir_travel


def _stagger_offset(row_idx: int, settings) -> float:
    if not settings.stagger_enabled:
        return 0.0
    # padrao deterministico de 2 passos (0, frac) — sem random
    frac = max(0.0, min(0.95, settings.stagger_fraction))
    return (row_idx % 2) * frac * settings.target_stitch_length_mm


def gerar_ops(
    poly_frame: Polygon | MultiPolygon,
    settings,
    reverse: bool = False,
) -> tuple[list[tuple[str, tuple[float, float]]], list[list[tuple[float, float]]], int]:
    """Retorna (ops, rows_debug, row_count)."""
    minx, miny, maxx, maxy = poly_frame.bounds
    ys = linhas_y(miny, maxy, settings.row_spacing_mm)
    if reverse:
        ys = list(reversed(ys))

    rows_pts: list[list[tuple[float, float]]] = []
    for i, y in enumerate(ys):
        segs = segmentos_da_linha(poly_frame, y, minx, maxx, settings.min_stitch_length_mm)
        if not segs:
            continue
        off = _stagger_offset(i, settings)
        linha_pts: list[tuple[float, float]] = []
        # marcador de "quebra" (buraco) entre segmentos: usamos None
        for j, (x0, x1) in enumerate(segs):
            p = distribuir(
                x0, x1, y,
                settings.target_stitch_length_mm,
                settings.min_stitch_length_mm,
                settings.max_stitch_length_mm,
                start_offset=off,
            )
            if j > 0:
                linha_pts.append(("__gap__", None))  # type: ignore[arg-type]
            linha_pts.extend(p)
        rows_pts.append(linha_pts)

    if not rows_pts:
        return [], [], 0

    # serpentina: inverte a ordem dos pontos em carreiras impares
    ops: list[tuple[str, tuple[float, float]]] = []
    ultimo: tuple[float, float] | None = None
    rows_debug: list[list[tuple[float, float]]] = []

    for ridx, linha in enumerate(rows_pts):
        # separa em sub-listas por "__gap__"
        subs: list[list[tuple[float, float]]] = [[]]
        for item in linha:
            if item[0] == "__gap__":
                subs.append([])
            else:
                subs[-1].append(item)
        subs = [s for s in subs if s]

        if settings.alternate_rows and ridx % 2 == 1:
            subs = list(reversed([list(reversed(s)) for s in subs]))

        pontos_da_linha: list[tuple[float, float]] = []
        for sidx, sub in enumerate(subs):
            if not sub:
                continue
            destino = sub[0]
            if ultimo is None:
                ops.append(("jump", destino))
            else:
                tipo = classificar(ultimo, destino, poly_frame, settings)
                if tipo == "jump":
                    ops.append(("jump", destino))
                else:
                    # pontos de deslocamento interno (contam como travel, nao como fill)
                    for mp in subdividir_travel(ultimo, destino, settings.max_stitch_length_mm):
                        ops.append(("travel", mp))
            for p in sub[1:]:
                ops.append(("stitch", p))
            ultimo = sub[-1]
            pontos_da_linha.extend(sub)
        rows_debug.append(pontos_da_linha)

    return ops, rows_debug, len(rows_debug)
