"""Normaliza pattern.global_commands num stream absoluto para os exportadores.

NAO reconstroi geometria. Apenas le os comandos ja gerados.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ...commands import CommandType


@dataclass
class NormCmd:
    kind: str            # STITCH | JUMP | COLOR_CHANGE | TRIM | STOP | END
    x_mm: float | None
    y_mm: float | None
    object_id: int | None = None
    thread_color_id: int | None = None
    layer: str = "top"


def normalizar(global_commands) -> tuple[list[NormCmd], list[str]]:
    out: list[NormCmd] = []
    errs: list[str] = []
    cx = cy = 0.0
    tem_pos = False
    encerrou = False

    for c in global_commands:
        tp = c.type.value if hasattr(c.type, "value") else str(c.type)
        if encerrou:
            errs.append("EXPORT_COMMAND_AFTER_END")
            break
        if tp in ("STITCH", "JUMP"):
            if c.x_mm is None or c.y_mm is None or not (
                math.isfinite(c.x_mm) and math.isfinite(c.y_mm)
            ):
                errs.append("EXPORT_COORD_INVALID")
                continue
            cx, cy = float(c.x_mm), float(c.y_mm)
            tem_pos = True
            out.append(NormCmd(tp, cx, cy, c.object_id, c.thread_color_id,
                               getattr(c, "layer", "top")))
        elif tp in ("TRIM", "STOP", "COLOR_CHANGE"):
            out.append(NormCmd(tp, cx if tem_pos else None, cy if tem_pos else None,
                               c.object_id, c.thread_color_id))
        elif tp == "END":
            out.append(NormCmd("END", cx if tem_pos else None, cy if tem_pos else None))
            encerrou = True
        else:
            errs.append("EXPORT_COMMAND_UNKNOWN")

    if not encerrou:
        errs.append("EXPORT_MISSING_END")
    return out, errs


def bounds_mm(norm: list[NormCmd]) -> list[float]:
    xs = [c.x_mm for c in norm if c.x_mm is not None]
    ys = [c.y_mm for c in norm if c.y_mm is not None]
    if not xs:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]


def contar(norm: list[NormCmd]) -> dict:
    return {
        "stitch": sum(1 for c in norm if c.kind == "STITCH"),
        "jump": sum(1 for c in norm if c.kind == "JUMP"),
        "trim": sum(1 for c in norm if c.kind == "TRIM"),
        "color_change": sum(1 for c in norm if c.kind == "COLOR_CHANGE"),
        "stop": sum(1 for c in norm if c.kind == "STOP"),
        "end": sum(1 for c in norm if c.kind == "END"),
    }
