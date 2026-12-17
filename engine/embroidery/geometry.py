"""Geometria confiavel para o motor de bordado. Tudo em milimetros."""
from __future__ import annotations

import math
from dataclasses import dataclass

from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.geometry.polygon import orient
from shapely.validation import make_valid


@dataclass(frozen=True)
class StitchPoint:
    x_mm: float
    y_mm: float

    def as_tuple(self) -> tuple[float, float]:
        return (self.x_mm, self.y_mm)

    def to_dict(self) -> dict:
        return {"x_mm": round(self.x_mm, 3), "y_mm": round(self.y_mm, 3)}

    def distance_to(self, other: "StitchPoint") -> float:
        return math.hypot(self.x_mm - other.x_mm, self.y_mm - other.y_mm)

    @staticmethod
    def from_xy(xy) -> "StitchPoint":
        return StitchPoint(float(xy[0]), float(xy[1]))


def _finite(pts) -> bool:
    for x, y in pts:
        if not (math.isfinite(x) and math.isfinite(y)):
            return False
    return True


def limpar_anel(pts: list[list[float]]) -> list[list[float]]:
    """Remove pontos consecutivos coincidentes; fecha o anel."""
    saida: list[list[float]] = []
    for p in pts:
        if not saida or (abs(saida[-1][0] - p[0]) > 1e-9 or abs(saida[-1][1] - p[1]) > 1e-9):
            saida.append([float(p[0]), float(p[1])])
    if len(saida) >= 3 and (saida[0][0] != saida[-1][0] or saida[0][1] != saida[-1][1]):
        saida.append([saida[0][0], saida[0][1]])
    return saida


@dataclass
class GeometriaResultado:
    poligono: Polygon | MultiPolygon | None
    reparada: bool
    valida: bool
    motivo: str | None = None


def construir_poligono(
    exterior: list[list[float]], holes: list[list[list[float]]] | None = None
) -> GeometriaResultado:
    """Constroi um Polygon valido a partir do contorno externo + buracos.

    Nunca ignora geometria quebrada em silencio: devolve `valida=False` + motivo.
    Tenta reparo controlado com make_valid / buffer(0).
    """
    holes = holes or []
    exterior = limpar_anel(exterior)
    if len(exterior) < 4 or not _finite(exterior):
        return GeometriaResultado(None, False, False, "exterior_degenerado")

    aneis_holes = []
    for h in holes:
        h2 = limpar_anel(h)
        if len(h2) >= 4 and _finite(h2):
            aneis_holes.append(h2)

    try:
        poly = Polygon(exterior, aneis_holes)
    except Exception as exc:  # noqa: BLE001
        return GeometriaResultado(None, False, False, f"construcao_falhou:{exc}")

    if poly.is_valid and poly.area > 0:
        return GeometriaResultado(orient(poly, sign=1.0), False, True)

    # reparo controlado
    reparada = make_valid(poly)
    if reparada.is_empty or reparada.area <= 0:
        reparada = poly.buffer(0)
    if reparada.is_empty or reparada.area <= 0:
        return GeometriaResultado(None, True, False, "reparo_sem_area")

    if reparada.geom_type == "Polygon":
        return GeometriaResultado(orient(reparada, 1.0), True, True, "make_valid")
    if reparada.geom_type == "MultiPolygon":
        partes = [orient(p, 1.0) for p in reparada.geoms if p.area > 0]
        if not partes:
            return GeometriaResultado(None, True, False, "multipolygon_vazio")
        return GeometriaResultado(MultiPolygon(partes), True, True, "make_valid_multi")
    if reparada.geom_type == "GeometryCollection":
        polys = [
            orient(g, 1.0)
            for g in reparada.geoms
            if g.geom_type == "Polygon" and g.area > 0
        ]
        if len(polys) == 1:
            return GeometriaResultado(polys[0], True, True, "collection")
        if polys:
            return GeometriaResultado(MultiPolygon(polys), True, True, "collection_multi")
    return GeometriaResultado(None, True, False, f"tipo_inesperado:{reparada.geom_type}")


def metricas(geom: Polygon | MultiPolygon) -> dict:
    minx, miny, maxx, maxy = geom.bounds
    w = maxx - minx
    h = maxy - miny
    perim = geom.length
    area = geom.area
    cx, cy = geom.centroid.x, geom.centroid.y
    compactness = (4.0 * math.pi * area) / (perim * perim) if perim > 0 else 0.0
    n_holes = 0
    if geom.geom_type == "Polygon":
        n_holes = len(geom.interiors)
    else:
        n_holes = sum(len(p.interiors) for p in geom.geoms)
    return {
        "area_mm2": area,
        "perimeter_mm": perim,
        "bbox_mm": [minx, miny, w, h],
        "centroid_mm": [cx, cy],
        "width_mm": w,
        "height_mm": h,
        "aspect_ratio": (w / h) if h > 0 else 0.0,
        "compactness": max(0.0, min(1.0, compactness)),
        "hole_count": n_holes,
        "component_count": 1 if geom.geom_type == "Polygon" else len(geom.geoms),
    }


def contorno_complexidade(area: float, perimetro: float) -> float:
    """0 = circulo; ~1 = muito recortado (razao isoperimetrica normalizada)."""
    if area <= 0 or perimetro <= 0:
        return 0.0
    ratio = (perimetro * perimetro) / (4.0 * math.pi * area)
    return float(max(0.0, min(1.0, (ratio - 1.0) / 6.0)))


def polygon_para_dict(geom: Polygon | MultiPolygon) -> dict:
    def anel(coords) -> list[list[float]]:
        return [[round(x, 3), round(y, 3)] for x, y in coords]

    if geom.geom_type == "Polygon":
        return {
            "type": "Polygon",
            "exterior_mm": anel(geom.exterior.coords),
            "holes_mm": [anel(r.coords) for r in geom.interiors],
        }
    return {
        "type": "MultiPolygon",
        "polygons": [
            {
                "exterior_mm": anel(p.exterior.coords),
                "holes_mm": [anel(r.coords) for r in p.interiors],
            }
            for p in geom.geoms
        ],
    }


def dict_para_polygon(d: dict) -> Polygon | MultiPolygon:
    if d["type"] == "Polygon":
        return Polygon(d["exterior_mm"], d.get("holes_mm", []))
    return MultiPolygon(
        [Polygon(p["exterior_mm"], p.get("holes_mm", [])) for p in d["polygons"]]
    )


def polyline_comprimento(pts: list[StitchPoint]) -> float:
    return sum(pts[i].distance_to(pts[i + 1]) for i in range(len(pts) - 1))


def linestring_de(pts: list[StitchPoint]) -> LineString | None:
    if len(pts) < 2:
        return None
    return LineString([p.as_tuple() for p in pts])
