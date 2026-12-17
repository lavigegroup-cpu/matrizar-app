"""Estimativa de tempo (spec 28-32). Considera stitches + jumps + trims + trocas + stops.

NAO e calibrado por maquina — o perfil default e UNVERIFIED_DEFAULT.
"""
from __future__ import annotations

from .types import MachineTimingProfile


def tempo_stitch_seg(profile: MachineTimingProfile) -> float:
    spm = max(1.0, profile.stitches_per_minute)
    return (60.0 / spm) * profile.acceleration_factor


def tempo_jump_seg(dist_mm: float, profile: MachineTimingProfile) -> float:
    v = max(1.0, profile.jump_speed_mm_per_second)
    # custo minimo por jump (assentamento) + deslocamento
    return 0.04 + (dist_mm / v) * profile.acceleration_factor


def tempo_total_seg(
    *, top_stitches: int, underlay_stitches: int, jump_distance_mm: float,
    jump_count: int, trim_count: int, color_change_count: int, stop_count: int,
    profile: MachineTimingProfile,
) -> float:
    t_stitch = (top_stitches + underlay_stitches) * tempo_stitch_seg(profile)
    v = max(1.0, profile.jump_speed_mm_per_second)
    t_jump = jump_count * 0.04 + (jump_distance_mm / v) * profile.acceleration_factor
    t_trim = trim_count * profile.trim_time_seconds
    t_cc = color_change_count * profile.color_change_time_seconds
    t_stop = stop_count * profile.stop_time_seconds
    return t_stitch + t_jump + t_trim + t_cc + t_stop
