"""Edge walk: running ao longo de um inset da borda do poligono."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon

from .running_underlay import reamostrar


def build(geom: Polygon | MultiPolygon, settings) -> tuple[list[list[list[float]]], list[str]]:
    """Retorna (lista_de_caminhos, warnings). Um caminho por componente/inset valido."""
    inset = max(0.15, settings.inset_mm)
    try:
        interno = geom.buffer(-inset, join_style=1)
    except Exception:  # noqa: BLE001
        return [], ["UNDERLAY_INVALID"]
    if interno.is_empty or interno.area <= 0:
        return [], ["UNDERLAY_TOO_DENSE"]  # regiao fina demais para edge walk

    comps = interno.geoms if interno.geom_type == "MultiPolygon" else [interno]
    caminhos: list[list[list[float]]] = []
    for g in comps:
        anel = [list(c) for c in g.exterior.coords]
        pts = reamostrar(anel, settings.stitch_length_mm)
        if len(pts) >= 3:
            caminhos.append(pts)
    if not caminhos:
        return [], ["UNDERLAY_TOO_DENSE"]
    return caminhos, []
