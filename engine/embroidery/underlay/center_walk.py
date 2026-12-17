"""Center walk: running simples ao longo da centerline (underlay de satin)."""
from __future__ import annotations

from .running_underlay import comprimento, reamostrar


def build(centerline_mm: list[list[float]], settings) -> tuple[list[list[float]], list[str]]:
    if not centerline_mm or len(centerline_mm) < 2:
        return [], ["UNDERLAY_INVALID"]
    pts = reamostrar(centerline_mm, settings.stitch_length_mm)
    if len(pts) < 2:
        return [], ["UNDERLAY_INVALID"]
    return pts, []
