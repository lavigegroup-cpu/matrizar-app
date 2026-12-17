"""Decoder: bytes DST -> comandos normalizados de volta em mm (para o roundtrip)."""
from __future__ import annotations

from ..common.coordinates import DSTCoordinateTransform, dst_units_to_mm
from .reader import read_dst_bytes


def decodificar_para_mm(raw: bytes, transform: DSTCoordinateTransform) -> dict:
    """Reconstroi os pontos em mm no espaco do pattern.

    O arquivo DST guarda Y invertido (cresce para cima); `transform.flip_y` desfaz isso.
    """
    lido = read_dst_bytes(raw)
    pontos_mm: list[tuple[float, float, str]] = []
    for xu, yu, kind in lido["stitches_units"]:
        x_mm = dst_units_to_mm(xu) + transform.origem_x_mm
        y_file_mm = dst_units_to_mm(yu)
        y_mm = (-y_file_mm if transform.flip_y else y_file_mm) + transform.origem_y_mm
        pontos_mm.append((x_mm, y_mm, kind))

    xs = [p[0] for p in pontos_mm]
    ys = [p[1] for p in pontos_mm]
    bounds = (
        [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)] if xs else [0, 0, 0, 0]
    )
    return {
        "header": lido["header"],
        "points_mm": pontos_mm,
        "bounds_mm": bounds,
        "record_count": lido["record_count"],
        "has_end": lido["has_end"],
        "byte_length": lido["byte_length"],
        "body_multiple_of_3": lido["body_multiple_of_3"],
        "stitch_count": sum(1 for _, _, k in pontos_mm if k == "STITCH"),
        "jump_count": sum(1 for _, _, k in pontos_mm if k == "JUMP"),
        "color_change_count": sum(1 for _, _, k in pontos_mm if k == "COLOR_CHANGE"),
        "final_point_mm": [pontos_mm[-1][0], pontos_mm[-1][1]] if pontos_mm else None,
    }
