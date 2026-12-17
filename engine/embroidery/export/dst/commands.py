"""DSTAdapter: global_commands (normalizados) -> stream absoluto em unidades DST.

Nao gera bytes. So prepara o que o writer precisa. Faz split de movimentos grandes
(so JUMP) e mede erro de quantizacao.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..common.coordinates import DST_MAX_DELTA_UNITS, DSTCoordinateTransform, split_movement
from ..common.normalize import NormCmd
from .constants import DEFAULT_TRIM_STRATEGY, TRIM_STRATEGY_OMIT


@dataclass
class AdaptedStream:
    # cada item: (kind, x_u, y_u)  — kind: STITCH|JUMP|COLOR_CHANGE|STOP|END
    items: list[tuple[str, int, int]]
    transform: DSTCoordinateTransform
    max_quantization_error_mm: float = 0.0
    mean_quantization_error_mm: float = 0.0
    movement_splits: int = 0
    trim_count: int = 0
    warnings: list[str] = field(default_factory=list)
    counts: dict = field(default_factory=dict)


def _origem_centro(norm: list[NormCmd]) -> tuple[float, float]:
    xs = [c.x_mm for c in norm if c.x_mm is not None]
    ys = [c.y_mm for c in norm if c.y_mm is not None]
    if not xs:
        return 0.0, 0.0
    return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0


def adaptar(
    norm: list[NormCmd],
    *,
    center_design: bool = True,
    trim_strategy: str = DEFAULT_TRIM_STRATEGY,
) -> AdaptedStream:
    ox, oy = _origem_centro(norm) if center_design else (0.0, 0.0)
    tf = DSTCoordinateTransform(ox, oy, flip_y=True)

    items: list[tuple[str, int, int]] = []
    erros_q: list[float] = []
    splits = 0
    trims = 0
    warnings: list[str] = []
    cur_u = (0, 0)   # o writer/maquina comeca na origem

    for nc in norm:
        if nc.kind in ("STITCH", "JUMP"):
            xu, yu = tf.to_writer_units(nc.x_mm, nc.y_mm)
            # erro de quantizacao (unidades -> mm de volta)
            xm, ym = tf.writer_units_to_mm(xu, yu)
            erros_q.append(math.hypot(xm - nc.x_mm, ym - nc.y_mm))

            dx, dy = xu - cur_u[0], yu - cur_u[1]
            if (abs(dx) > DST_MAX_DELTA_UNITS or abs(dy) > DST_MAX_DELTA_UNITS):
                if nc.kind == "STITCH":
                    # STITCH grande nao deveria existir; nao inventamos ponto -> vira JUMP+STITCH
                    warnings.append("DST_COORDINATE_OUT_OF_RANGE")
                passos = split_movement(dx, dy, DST_MAX_DELTA_UNITS)
                warnings.append("DST_MOVEMENT_SPLIT")
                acc = cur_u
                for k, (sx, sy) in enumerate(passos):
                    acc = (acc[0] + sx, acc[1] + sy)
                    ultimo = k == len(passos) - 1
                    # segmentos intermediarios sempre JUMP; nunca STITCH falso
                    kind = nc.kind if ultimo else "JUMP"
                    items.append((kind, acc[0], acc[1]))
                    if not ultimo:
                        splits += 1
                cur_u = (xu, yu)
            else:
                items.append((nc.kind, xu, yu))
                cur_u = (xu, yu)

        elif nc.kind == "TRIM":
            trims += 1
            if trim_strategy == TRIM_STRATEGY_OMIT:
                warnings.append("DST_TRIM_NOT_EXPLICITLY_REPRESENTABLE")
                # nao emite registro; o proximo movimento ja e JUMP
            else:
                items.append(("TRIM", cur_u[0], cur_u[1]))

        elif nc.kind == "COLOR_CHANGE":
            items.append(("COLOR_CHANGE", cur_u[0], cur_u[1]))

        elif nc.kind == "STOP":
            warnings.append("DST_STOP_MAPPING_UNCERTAIN")
            items.append(("STOP", cur_u[0], cur_u[1]))

        elif nc.kind == "END":
            items.append(("END", cur_u[0], cur_u[1]))

    max_q = max(erros_q) if erros_q else 0.0
    mean_q = (sum(erros_q) / len(erros_q)) if erros_q else 0.0
    if max_q > 0.075:
        warnings.append("DST_QUANTIZATION_HIGH")

    return AdaptedStream(
        items=items,
        transform=tf,
        max_quantization_error_mm=max_q,
        mean_quantization_error_mm=mean_q,
        movement_splits=splits,
        trim_count=trims,
        warnings=sorted(set(warnings)),
        counts={
            "stitch": sum(1 for k, *_ in items if k == "STITCH"),
            "jump": sum(1 for k, *_ in items if k == "JUMP"),
            "color_change": sum(1 for k, *_ in items if k == "COLOR_CHANGE"),
            "stop": sum(1 for k, *_ in items if k == "STOP"),
            "end": sum(1 for k, *_ in items if k == "END"),
        },
    )
