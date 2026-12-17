"""Light fill underlay: uma camada de tatami mais espacada, em outro angulo."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon

from ..fill import FillRequest, FillSettings, generate_fill


def build(
    geom: Polygon | MultiPolygon,
    top_fill_angle_deg: float,
    settings,
    object_id: int | None,
    thread_color_id: int | None,
) -> tuple[list, list[str], float]:
    """Retorna (commands, warnings, path_length_mm). Commands ainda SEM layer setado."""
    angulo = (float(top_fill_angle_deg) + float(settings.fill_angle_offset_deg)) % 180.0
    fs = FillSettings(
        row_spacing_mm=max(0.8, settings.fill_row_spacing_mm),
        target_stitch_length_mm=max(3.0, settings.stitch_length_mm + 0.5),
        min_stitch_length_mm=1.2,
        max_stitch_length_mm=settings.max_stitch_length_mm,
        angle_deg=angulo,
        alternate_rows=True,
        stagger_enabled=False,     # underlay nao precisa de stagger
        min_region_mm2=4.0,
        min_width_mm=1.0,
    )
    res = generate_fill(
        FillRequest(polygon=geom, settings=fs, object_id=object_id, thread_color_id=thread_color_id)
    )
    if res.stitch_count < 2:
        return [], ["UNDERLAY_TOO_SPARSE"] if not res.warnings else res.warnings, 0.0
    return res.commands, [], res.path_length_mm
