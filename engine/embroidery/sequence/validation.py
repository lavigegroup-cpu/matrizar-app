"""GlobalSequenceValidator (spec 43): coerencia da sequencia global de comandos."""
from __future__ import annotations

import math

from ..commands import CommandType

_MAX_TRAVEL_STITCH_MM = 12.0


def validar_sequencia_global(
    result, objetos, palette_size: int, settings=None
) -> tuple[list[str], list[str]]:
    """Retorna (errors, warnings) como listas de codigos."""
    errors: list[str] = []
    warnings: list[str] = list(result.warnings)
    cmds = result.commands

    # exatamente um END, nada depois
    ends = [i for i, c in enumerate(cmds) if c.type == CommandType.END]
    if len(ends) != 1:
        errors.append("SEQUENCE_COMMAND_INVALID")
    elif ends[0] != len(cmds) - 1:
        errors.append("SEQUENCE_COMMAND_INVALID")

    planned_ids = {o.id for o in objetos if o.status == "PLANNED"}
    validos_ids = {o.id for o in objetos}
    cor_por_obj = {o.id: o.thread_color_id for o in objetos}

    cor_atual = None
    ult = None
    vistos_obj: set[int] = set()
    ordem_obj: list[int] = []
    layer_por_obj: dict[int, str] = {}

    for c in cmds:
        if c.type in (CommandType.STITCH, CommandType.JUMP):
            if c.x_mm is None or c.y_mm is None or not (
                math.isfinite(c.x_mm) and math.isfinite(c.y_mm)
            ):
                errors.append("SEQUENCE_COMMAND_INVALID")
                continue
            if c.object_id is not None and c.object_id not in validos_ids:
                errors.append("SEQUENCE_COMMAND_INVALID")
            if c.type == CommandType.STITCH and c.object_id is not None:
                if c.object_id not in vistos_obj:
                    vistos_obj.add(c.object_id)
                    ordem_obj.append(c.object_id)
                lay = getattr(c, "layer", "top")
                # underlay nunca depois do top do MESMO objeto
                if layer_por_obj.get(c.object_id) == "top" and lay == "underlay":
                    errors.append("SEQUENCE_COMMAND_INVALID")
                layer_por_obj[c.object_id] = lay
                if ult is not None:
                    d = math.hypot(c.x_mm - ult[0], c.y_mm - ult[1])
                    if d > _MAX_TRAVEL_STITCH_MM:
                        warnings.append("SEQUENCE_TRAVEL_UNSAFE")
                ult = (c.x_mm, c.y_mm)
            else:
                ult = (c.x_mm, c.y_mm)
        elif c.type == CommandType.COLOR_CHANGE:
            if c.thread_color_id is None or not (0 <= c.thread_color_id < max(1, palette_size)):
                errors.append("SEQUENCE_COMMAND_INVALID")
            if c.thread_color_id == cor_atual:
                warnings.append("SEQUENCE_COMMAND_INVALID")
            cor_atual = c.thread_color_id
            ult = None
        elif c.type == CommandType.TRIM:
            ult = None

    # todos os planned aparecem exatamente uma vez
    for oid in planned_ids:
        if oid not in vistos_obj:
            warnings.append("SEQUENCE_OBJECT_NOT_PLANNED")

    # ordem respeita object_order do resultado
    if [o for o in ordem_obj if o in planned_ids] != [
        o for o in result.object_order if o in planned_ids
    ]:
        warnings.append("SEQUENCE_COMMAND_INVALID")

    return sorted(set(errors)), sorted(set(warnings))
