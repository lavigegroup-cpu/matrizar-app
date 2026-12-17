"""Adapter generico de formato: NormCmd stream -> stream absoluto em unidades do formato.

Reusado por PES e JEF (o DST tem o seu proprio, por historico). Faz recentragem,
quantizacao, flip de Y, split de movimentos grandes (so JUMP) e mede quantizacao.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .coordinates import split_movement
from .normalize import NormCmd


@dataclass
class FormatStream:
    items: list[tuple[str, int, int]]           # (kind, x_u, y_u) absolutos
    origem_mm: tuple[float, float]
    unit_mm: float
    max_quantization_error_mm: float = 0.0
    mean_quantization_error_mm: float = 0.0
    movement_splits: int = 0
    trim_count: int = 0
    stop_count: int = 0
    color_change_count: int = 0
    warnings: list[str] = field(default_factory=list)
    counts: dict = field(default_factory=dict)


def _round_half_away(v: float) -> int:
    return int(math.floor(v + 0.5)) if v >= 0 else int(math.ceil(v - 0.5))


def _centro(norm: list[NormCmd]) -> tuple[float, float]:
    xs = [c.x_mm for c in norm if c.x_mm is not None]
    ys = [c.y_mm for c in norm if c.y_mm is not None]
    if not xs:
        return 0.0, 0.0
    return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0


def adaptar_formato(
    norm: list[NormCmd],
    *,
    unit_mm: float,
    max_delta: int,
    flip_y: bool = True,
    center_design: bool = True,
    trim_strategy: str = "omit",
    prefix: str = "FMT",
) -> FormatStream:
    ox, oy = _centro(norm) if center_design else (0.0, 0.0)

    def to_units(x_mm: float, y_mm: float) -> tuple[int, int]:
        xu = _round_half_away((x_mm - ox) / unit_mm)
        yv = (y_mm - oy)
        yu = _round_half_away((-yv if flip_y else yv) / unit_mm)
        return xu, yu

    def to_mm(xu: int, yu: int) -> tuple[float, float]:
        xm = xu * unit_mm + ox
        ym = yu * unit_mm
        return xm, (-ym if flip_y else ym) + oy

    items: list[tuple[str, int, int]] = []
    erros_q: list[float] = []
    splits = trims = stops = ccs = 0
    warnings: list[str] = []
    cur = (0, 0)

    for nc in norm:
        if nc.kind in ("STITCH", "JUMP"):
            xu, yu = to_units(nc.x_mm, nc.y_mm)
            xm, ym = to_mm(xu, yu)
            erros_q.append(math.hypot(xm - nc.x_mm, ym - nc.y_mm))
            dx, dy = xu - cur[0], yu - cur[1]
            if abs(dx) > max_delta or abs(dy) > max_delta:
                if nc.kind == "STITCH":
                    warnings.append(f"{prefix}_COORDINATE_OUT_OF_RANGE")
                acc = cur
                passos = split_movement(dx, dy, max_delta)
                warnings.append(f"{prefix}_MOVEMENT_SPLIT")
                for k, (sx, sy) in enumerate(passos):
                    acc = (acc[0] + sx, acc[1] + sy)
                    ultimo = k == len(passos) - 1
                    items.append((nc.kind if ultimo else "JUMP", acc[0], acc[1]))
                    if not ultimo:
                        splits += 1
                cur = (xu, yu)
            else:
                items.append((nc.kind, xu, yu))
                cur = (xu, yu)
        elif nc.kind == "TRIM":
            trims += 1
            if trim_strategy == "omit":
                warnings.append(f"{prefix}_TRIM_MAPPING_WARNING")
            else:
                items.append(("TRIM", cur[0], cur[1]))
        elif nc.kind == "COLOR_CHANGE":
            ccs += 1
            items.append(("COLOR_CHANGE", cur[0], cur[1]))
        elif nc.kind == "STOP":
            stops += 1
            warnings.append(f"{prefix}_STOP_MAPPING_WARNING")
            items.append(("STOP", cur[0], cur[1]))
        elif nc.kind == "END":
            items.append(("END", cur[0], cur[1]))

    max_q = max(erros_q) if erros_q else 0.0
    mean_q = (sum(erros_q) / len(erros_q)) if erros_q else 0.0
    if max_q > unit_mm * 0.75:
        warnings.append(f"{prefix}_QUANTIZATION_HIGH")

    return FormatStream(
        items=items, origem_mm=(ox, oy), unit_mm=unit_mm,
        max_quantization_error_mm=max_q, mean_quantization_error_mm=mean_q,
        movement_splits=splits, trim_count=trims, stop_count=stops,
        color_change_count=ccs, warnings=sorted(set(warnings)),
        counts={
            "stitch": sum(1 for k, *_ in items if k == "STITCH"),
            "jump": sum(1 for k, *_ in items if k == "JUMP"),
            "color_change": ccs, "stop": stops,
            "end": sum(1 for k, *_ in items if k == "END"),
        },
    )
