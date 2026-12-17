"""Interpretador: percorre global_commands e produz timeline + checkpoints + estado.

NAO reconstroi o bordado a partir da imagem. Cada comando atualiza SimulationState.
"""
from __future__ import annotations

import math

from ..commands import CommandType
from .time_estimator import tempo_jump_seg, tempo_stitch_seg
from .types import (
    Checkpoint,
    MachineTimingProfile,
    SimulationEvent,
    SimulationState,
)

CHECKPOINT_A_CADA = 800


def interpretar(commands, palette_size: int, profile: MachineTimingProfile):
    """Retorna (events, checkpoints, final_state, contadores, warnings, errors)."""
    st = SimulationState()
    events: list[SimulationEvent] = []
    checkpoints: list[Checkpoint] = [Checkpoint(0, 0, st.copia())]
    warnings: list[str] = []
    errors: list[str] = []

    c_stitch = c_jump = c_trim = c_cc = c_stop = 0
    c_top = c_under = 0
    jump_dist = 0.0
    path_len = 0.0
    minx = miny = math.inf
    maxx = maxy = -math.inf
    encerrou = False
    t_stitch = tempo_stitch_seg(profile)

    for i, c in enumerate(commands):
        st.command_index = i
        if encerrou:
            errors.append("SIMULATION_COMMAND_AFTER_END")
            break

        tp = c.type.value if hasattr(c.type, "value") else str(c.type)

        if tp == "END":
            events.append(SimulationEvent(i, "END", st.elapsed_seconds, st.elapsed_seconds,
                                          None, None, st.current_object_id,
                                          st.current_thread_color_id, st.current_layer))
            encerrou = True
            continue

        if tp in ("STITCH", "JUMP"):
            if c.x_mm is None or c.y_mm is None or not (
                math.isfinite(c.x_mm) and math.isfinite(c.y_mm)
            ):
                errors.append("SIMULATION_INVALID_COMMAND")
                continue
            frm = [st.current_x_mm, st.current_y_mm]
            to = [float(c.x_mm), float(c.y_mm)]
            d = math.hypot(to[0] - frm[0], to[1] - frm[1])
            t0 = st.elapsed_seconds

            if tp == "STITCH":
                dur = t_stitch
                st.needle_down = True
                st.trimmed = False
                c_stitch += 1
                st.stitch_index = c_stitch
                lay = getattr(c, "layer", "top")
                if lay == "underlay":
                    c_under += 1
                else:
                    c_top += 1
                path_len += d
                if st.current_thread_color_id is None and c.thread_color_id is not None:
                    st.current_thread_color_id = c.thread_color_id
                if c.thread_color_id is None and st.current_thread_color_id is None:
                    warnings.append("SIMULATION_POSITION_UNKNOWN")
                st.current_layer = lay
            else:  # JUMP
                dur = tempo_jump_seg(d, profile)
                st.needle_down = False
                c_jump += 1
                jump_dist += d
                lay = getattr(c, "layer", "top")

            if c.object_id is not None:
                st.current_object_id = c.object_id
            if c.thread_color_id is not None:
                if 0 <= c.thread_color_id < max(1, palette_size):
                    st.current_thread_color_id = c.thread_color_id
                else:
                    warnings.append("SIMULATION_UNKNOWN_COLOR")

            st.current_x_mm, st.current_y_mm = to[0], to[1]
            st.elapsed_seconds = t0 + dur
            minx, miny = min(minx, to[0]), min(miny, to[1])
            maxx, maxy = max(maxx, to[0]), max(maxy, to[1])
            events.append(SimulationEvent(
                i, tp, t0, st.elapsed_seconds, frm, to, st.current_object_id,
                st.current_thread_color_id, lay,
                {"d": round(d, 3)},
            ))

        elif tp == "TRIM":
            c_trim += 1
            st.trimmed = True
            st.needle_down = False
            dt = profile.trim_time_seconds
            events.append(SimulationEvent(i, "TRIM", st.elapsed_seconds,
                                          st.elapsed_seconds + dt, None, None,
                                          st.current_object_id, st.current_thread_color_id,
                                          st.current_layer))
            st.elapsed_seconds += dt

        elif tp == "COLOR_CHANGE":
            c_cc += 1
            if c.thread_color_id is None or not (
                0 <= c.thread_color_id < max(1, palette_size)
            ):
                warnings.append("SIMULATION_UNKNOWN_COLOR")
            else:
                st.current_thread_color_id = c.thread_color_id
            st.trimmed = True
            dt = profile.color_change_time_seconds
            events.append(SimulationEvent(i, "COLOR_CHANGE", st.elapsed_seconds,
                                          st.elapsed_seconds + dt, None, None,
                                          st.current_object_id, st.current_thread_color_id,
                                          st.current_layer))
            st.elapsed_seconds += dt

        elif tp == "STOP":
            c_stop += 1
            dt = profile.stop_time_seconds
            events.append(SimulationEvent(i, "STOP", st.elapsed_seconds,
                                          st.elapsed_seconds + dt, None, None,
                                          st.current_object_id, st.current_thread_color_id,
                                          st.current_layer))
            st.elapsed_seconds += dt
        else:
            errors.append("SIMULATION_INVALID_COMMAND")

        if len(events) % CHECKPOINT_A_CADA == 0 and events:
            checkpoints.append(Checkpoint(i, len(events), st.copia()))

    if not encerrou:
        warnings.append("SIMULATION_INVALID_COMMAND")

    if minx is math.inf:
        bounds = [0.0, 0.0, 0.0, 0.0]
    else:
        bounds = [minx, miny, maxx - minx, maxy - miny]

    contadores = {
        "stitch": c_stitch, "jump": c_jump, "trim": c_trim, "color_change": c_cc,
        "stop": c_stop, "top": c_top, "underlay": c_under,
        "jump_distance_mm": jump_dist, "path_length_mm": path_len,
    }
    return events, checkpoints, st, contadores, bounds, warnings, errors
