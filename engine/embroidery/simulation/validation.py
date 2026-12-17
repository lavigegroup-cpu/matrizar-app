"""SimulationValidator (spec 43-44): timeline monotonica + metricas batendo com a sequencia."""
from __future__ import annotations

import math


def validar_simulacao(result, seq_metrics: dict | None) -> tuple[list[str], list[str]]:
    errors: list[str] = list(result.errors)
    warnings: list[str] = list(result.warnings)

    # timeline monotonica e sem NaN
    t = -1.0
    for ev in result.events:
        if not (math.isfinite(ev.start_time) and math.isfinite(ev.end_time)):
            errors.append("SIMULATION_INVALID_COMMAND")
            continue
        if ev.start_time + 1e-6 < t:
            errors.append("SIMULATION_INVALID_COMMAND")
        t = max(t, ev.end_time)
        for p in (ev.frm, ev.to):
            if p is not None and not (math.isfinite(p[0]) and math.isfinite(p[1])):
                errors.append("SIMULATION_POSITION_UNKNOWN")

    if result.total_seconds < 0:
        errors.append("SIMULATION_INVALID_COMMAND")

    # END presente e unico
    ends = [e for e in result.events if e.type == "END"]
    if len(ends) != 1 or (result.events and result.events[-1].type != "END"):
        errors.append("SIMULATION_INVALID_COMMAND")

    # metricas batem com a sequencia global
    if seq_metrics:
        pares = [
            ("stitch_count", "total_stitch_count", result.stitch_count),
            ("jump_count", "sequence_jump_count", result.jump_count),
            ("trim_count", "sequence_trim_count", result.trim_count),
            ("color_change_count", "sequence_color_change_count", result.color_change_count),
        ]
        for _nome, chave, val in pares:
            esperado = seq_metrics.get(chave)
            if esperado is not None and int(esperado) != int(val):
                errors.append("SIMULATION_INVALID_COMMAND")

    return sorted(set(errors)), sorted(set(warnings))
