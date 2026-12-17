"""Validacao comum pre-export: pattern precisa estar tecnicamente pronto."""
from __future__ import annotations

from .normalize import contar, normalizar


def validar_pre_export(pattern) -> tuple[list[str], list[str]]:
    """Retorna (errors, warnings). Nao considera PHYSICAL_VALIDATION_PENDING (spec 32)."""
    errors: list[str] = []
    warnings: list[str] = []
    md = pattern.metadata or {}

    gc = pattern.global_commands
    if not gc:
        errors.append("DST_SEQUENCE_INVALID")
        return errors, warnings

    if not md.get("sequence_ok", True):
        errors.append("DST_SEQUENCE_INVALID")
    if md.get("simulation_ok") is False:
        errors.append("DST_SEQUENCE_INVALID")
    if not md.get("ready_for_machine_export", False):
        warnings.append("DST_PATTERN_NOT_READY")

    norm, errs = normalizar(gc)
    errors += errs
    c = contar(norm)
    if c["end"] != 1:
        errors.append("DST_MISSING_END")
    if c["stitch"] + c["jump"] < 2:
        errors.append("DST_SEQUENCE_INVALID")

    # thread refs coerentes
    pal = len(pattern.palette)
    for nc in norm:
        if nc.kind == "COLOR_CHANGE" and nc.thread_color_id is not None:
            if not (0 <= nc.thread_color_id < max(1, pal)):
                warnings.append("DST_THREAD_REF_INCONSISTENT")

    return sorted(set(errors)), sorted(set(warnings))
