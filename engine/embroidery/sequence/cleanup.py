"""Pos-processador: remove comandos redundantes (spec 23-24)."""
from __future__ import annotations

import math

from ..commands import CommandType, EmbroideryCommand

_EPS = 1e-4


def _mesma_coord(a, b) -> bool:
    return (
        a.x_mm is not None and b.x_mm is not None
        and math.hypot(a.x_mm - b.x_mm, a.y_mm - b.y_mm) < _EPS
    )


def limpar_redundantes(cmds: list[EmbroideryCommand]) -> tuple[list[EmbroideryCommand], list[str]]:
    out: list[EmbroideryCommand] = []
    warnings: list[str] = []

    for c in cmds:
        if c.type == CommandType.END:
            # so um END, e nada depois dele
            if out and out[-1].type == CommandType.END:
                continue
            out.append(c)
            continue
        if out and out[-1].type == CommandType.END:
            warnings.append("SEQUENCE_COMMAND_INVALID")
            continue

        if c.type == CommandType.JUMP:
            prev = out[-1] if out else None
            if prev is not None and prev.type == CommandType.JUMP:
                # JUMP seguido de JUMP -> mantem so o ultimo destino
                out[-1] = c
                continue
            if prev is not None and prev.type == CommandType.STITCH and _mesma_coord(prev, c):
                continue  # JUMP para a posicao atual e inutil
            out.append(c)
            continue

        if c.type == CommandType.TRIM:
            if out and out[-1].type in (CommandType.TRIM, CommandType.COLOR_CHANGE):
                continue
            out.append(c)
            continue

        if c.type == CommandType.COLOR_CHANGE:
            if out and out[-1].type == CommandType.COLOR_CHANGE:
                out[-1] = c
                continue
            out.append(c)
            continue

        if c.type == CommandType.STITCH:
            prev = out[-1] if out else None
            if (
                prev is not None and prev.type == CommandType.STITCH
                and _mesma_coord(prev, c)
                and getattr(prev, "layer", "top") == getattr(c, "layer", "top")
            ):
                continue  # STITCH duplicado patologico
            out.append(c)
            continue

        out.append(c)

    if not out or out[-1].type != CommandType.END:
        out.append(EmbroideryCommand(CommandType.END))
    return out, warnings
