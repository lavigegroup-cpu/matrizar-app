"""Offset controlado de poligono (shapely buffer) com validacao de holes/validade."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon
from shapely.validation import make_valid


def offset_poligono(
    geom: Polygon | MultiPolygon, delta_mm: float, epsilon_mm: float
) -> tuple[Polygon | MultiPolygon | None, str | None]:
    """Expande (delta>0) ou contrai (delta<0) o poligono preservando holes.

    Retorna (geom_novo, motivo_falha). Se o resultado for invalido/vazio -> (None, motivo).
    """
    if abs(delta_mm) < epsilon_mm:
        return geom, None
    try:
        # join_style=2 (mitre) exagera cantos; usamos round (1) para estabilidade
        novo = geom.buffer(delta_mm, join_style=1, cap_style=1)
    except Exception as exc:  # noqa: BLE001
        return None, f"buffer_falhou:{exc}"

    if novo.is_empty or novo.area <= 0:
        return None, "resultado_vazio"
    if not novo.is_valid:
        novo = make_valid(novo)
        if novo.is_empty or novo.area <= 0:
            return None, "reparo_sem_area"
    if novo.geom_type not in ("Polygon", "MultiPolygon"):
        # GeometryCollection etc. -> tenta extrair poligonos
        polys = [g for g in getattr(novo, "geoms", []) if g.geom_type == "Polygon" and g.area > 0]
        if not polys:
            return None, f"tipo_inesperado:{novo.geom_type}"
        novo = polys[0] if len(polys) == 1 else MultiPolygon(polys)
    return novo, None


def contar_holes(geom: Polygon | MultiPolygon) -> list[float]:
    """Areas dos holes (anel interno)."""
    areas: list[float] = []
    for g in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
        for anel in g.interiors:
            try:
                areas.append(Polygon(anel).area)
            except Exception:  # noqa: BLE001
                areas.append(0.0)
    return areas
