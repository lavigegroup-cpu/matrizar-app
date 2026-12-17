"""Orquestra a simulacao a partir de um EmbroideryPattern (usa global_commands)."""
from __future__ import annotations

from ..version import SIMULATION_RENDERER_VERSION, TIMING_PROFILE_VERSION
from .analysis import analisar, warnings_de_analise
from .interpreter import interpretar
from .renderer import render_final_png
from .time_estimator import tempo_total_seg
from .types import MachineTimingProfile, SimulationResult
from .validation import validar_simulacao


def _palette_rgb(pattern):
    out = []
    for c in pattern.palette:
        rgb = getattr(c, "rgb", None)
        if rgb:
            out.append(tuple(rgb))
            continue
        hx = getattr(c, "hex", None)
        if hx:
            hx = hx.lstrip("#")
            out.append(tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4)))
        else:
            out.append((80, 80, 80))
    return out


def simular_pattern(
    pattern,
    *,
    profile: MachineTimingProfile | None = None,
    render: bool = True,
    seq_metrics: dict | None = None,
) -> SimulationResult:
    profile = profile or MachineTimingProfile()
    cmds = pattern.global_commands or pattern.commands
    palette = _palette_rgb(pattern)

    events, checkpoints, final_state, cont, bounds, warns, errs = interpretar(
        cmds, len(palette), profile
    )

    objetos_meta = [
        {
            "id": o.id,
            "thread_color_id": o.thread_color_id,
            "sequence_index": (o.stitch_summary or {}).get("sequence_index"),
            "top_stitch_count": (o.stitch_summary or {}).get("top_stitch_count", 0),
            "underlay_stitch_count": (o.stitch_summary or {}).get("underlay_stitch_count", 0),
            "entry_point_mm": (o.stitch_summary or {}).get("entry_point_mm"),
            "exit_point_mm": (o.stitch_summary or {}).get("exit_point_mm"),
            "path_length_mm": (o.stitch_summary or {}).get("path_length_mm", 0.0),
            "strategy": o.strategy,
        }
        for o in pattern.objects
        if o.status == "PLANNED"
    ]

    analysis = analisar(events, cont, bounds, palette, objetos_meta)
    warns = list(warns) + warnings_de_analise(analysis)
    warns.append("SIMULATION_TIMING_UNVERIFIED")

    total_s = tempo_total_seg(
        top_stitches=cont["top"], underlay_stitches=cont["underlay"],
        jump_distance_mm=cont["jump_distance_mm"], jump_count=cont["jump"],
        trim_count=cont["trim"], color_change_count=cont["color_change"],
        stop_count=cont["stop"], profile=profile,
    )
    final_state.elapsed_seconds = total_s

    res = SimulationResult(
        events=events,
        checkpoints=checkpoints,
        final_state=final_state,
        total_seconds=total_s,
        stitch_count=cont["stitch"],
        jump_count=cont["jump"],
        trim_count=cont["trim"],
        color_change_count=cont["color_change"],
        stop_count=cont["stop"],
        top_stitch_count=cont["top"],
        underlay_stitch_count=cont["underlay"],
        jump_distance_mm=cont["jump_distance_mm"],
        stitch_path_length_mm=cont["path_length_mm"],
        bounds_mm=bounds,
        analysis=analysis,
        warnings=warns,
        errors=errs,
        metadata={
            "renderer_version": SIMULATION_RENDERER_VERSION,
            "timing_profile_version": TIMING_PROFILE_VERSION,
            "timing_profile": {
                "stitches_per_minute": profile.stitches_per_minute,
                "jump_speed_mm_per_second": profile.jump_speed_mm_per_second,
                "trim_time_seconds": profile.trim_time_seconds,
                "color_change_time_seconds": profile.color_change_time_seconds,
                "stop_time_seconds": profile.stop_time_seconds,
                "acceleration_factor": profile.acceleration_factor,
                "verified": profile.verified,
            },
            "objects": objetos_meta,
        },
    )

    errors2, warns2 = validar_simulacao(res, seq_metrics)
    res.errors = errors2
    res.warnings = warns2
    res.metadata["valid"] = not errors2

    if render:
        res.metadata["final_preview_png_base64"] = render_final_png(
            events, palette, pattern.width_mm, pattern.height_mm, show_underlay=False
        )
        res.metadata["final_preview_debug_png_base64"] = render_final_png(
            events, palette, pattern.width_mm, pattern.height_mm, show_underlay=True
        )
    return res


def timeline_compacta(res: SimulationResult, max_eventos: int = 60000) -> dict:
    """Timeline enxuta para o player web (procedural, sem PNG por frame)."""
    evs = res.events
    passo = max(1, len(evs) // max_eventos)
    return {
        "total_seconds": round(res.total_seconds, 3),
        "bounds_mm": [round(v, 3) for v in res.bounds_mm],
        "event_count": len(evs),
        "sampled_step": passo,
        "events": [e.to_dict() for e in evs[::passo]],
        "checkpoints": [c.to_dict() for c in res.checkpoints],
    }
