"""Shape fidelity: a cobertura planejada (top-stitches) representa a arte processada?

Rasteriza a mascara da arte (poligonos das regioes, ja na escala fisica correta) e a
mascara aproximada dos top-stitches, na mesma resolucao, e compara.

NAO substitui teste fisico. E validacao geometrica: detecta quando o pattern deixou de
representar suficientemente a arte (ex.: silhueta virou um borrao de scanlines, uma
regiao principal sumiu, cobertura em area visualmente vazia).

Threshold `min_iou` e de SEGURANCA e AINDA NAO CALIBRADO. Nao ajustar so para um caso
passar — se uma geometria legitima cair abaixo, investigar a causa.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

import numpy as np
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

# resolucao do raster de comparacao
_PX_PER_MM = 5.0        # 0.2 mm/px
_MAX_SIDE = 1400        # teto de seguranca
_STROKE_MM = 0.5        # "espessura" dada a cada linha de ponto ao rasterizar cobertura
_MAIN_REGION_FRAC = 0.08  # regiao com area >= 8% da arte e "principal"

DEFAULT_MIN_IOU = 0.75   # SEGURANCA, nao calibrado (bloqueio inicial; ver docs)


@dataclass(frozen=True)
class ShapeFidelity:
    iou: float
    precision: float          # fracao dos pontos que caem dentro da arte
    recall: float             # fracao da arte coberta pelos pontos
    boundary_mean_dev_mm: float
    missing_region_count: int  # regioes principais quase sem cobertura
    unexpected_coverage_frac: float  # cobertura fora da arte / area coberta
    min_iou: float
    ok: bool
    warnings: tuple[str, ...]
    status: str               # "OK" | "LOW_SHAPE_FIDELITY" | "PATTERN_MISSING_REGION"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["warnings"] = list(self.warnings)
        for k in ("iou", "precision", "recall", "boundary_mean_dev_mm",
                  "unexpected_coverage_frac"):
            d[k] = round(float(getattr(self, k)), 4)
        return d


def _bounds_uniao(geoms) -> tuple[float, float, float, float] | None:
    xs0 = ys0 = math.inf
    xs1 = ys1 = -math.inf
    for g in geoms:
        if g is None or g.is_empty:
            continue
        a, b, c, d = g.bounds
        xs0, ys0 = min(xs0, a), min(ys0, b)
        xs1, ys1 = max(xs1, c), max(ys1, d)
    if not math.isfinite(xs0):
        return None
    return (xs0, ys0, xs1, ys1)


def _raster_poligonos(geoms, origin, ppm, shape) -> np.ndarray:
    from PIL import Image, ImageDraw

    ox, oy = origin
    ny, nx = shape
    img = Image.new("L", (nx, ny), 0)
    dr = ImageDraw.Draw(img)

    def _desenha(poly: Polygon):
        ext = [((x - ox) * ppm, (y - oy) * ppm) for x, y in poly.exterior.coords]
        if len(ext) >= 3:
            dr.polygon(ext, fill=255)
        for anel in poly.interiors:
            hole = [((x - ox) * ppm, (y - oy) * ppm) for x, y in anel.coords]
            if len(hole) >= 3:
                dr.polygon(hole, fill=0)

    for g in geoms:
        if g is None or g.is_empty:
            continue
        if g.geom_type == "Polygon":
            _desenha(g)
        elif g.geom_type in ("MultiPolygon", "GeometryCollection"):
            for p in g.geoms:
                if p.geom_type == "Polygon":
                    _desenha(p)
    return np.asarray(img, dtype=bool)


def _raster_linhas(polylines_mm, origin, ppm, shape, stroke_mm) -> np.ndarray:
    from PIL import Image, ImageDraw

    ox, oy = origin
    ny, nx = shape
    img = Image.new("L", (nx, ny), 0)
    dr = ImageDraw.Draw(img)
    w = max(1, int(round(stroke_mm * ppm)))
    for pts in polylines_mm:
        if len(pts) < 2:
            if len(pts) == 1:
                x, y = pts[0]
                cx, cy = (x - ox) * ppm, (y - oy) * ppm
                dr.ellipse([cx - w, cy - w, cx + w, cy + w], fill=255)
            continue
        xy = [((x - ox) * ppm, (y - oy) * ppm) for x, y in pts]
        dr.line(xy, fill=255, width=w, joint="curve")
    return np.asarray(img, dtype=bool)


def compute_shape_fidelity(
    region_geoms_mm: list[Polygon | MultiPolygon],
    stitch_polylines_mm: list[list[tuple[float, float]]],
    *,
    min_iou: float = DEFAULT_MIN_IOU,
) -> ShapeFidelity:
    geoms = [g for g in region_geoms_mm if g is not None and not g.is_empty]
    warns: list[str] = []

    if not geoms:
        return ShapeFidelity(
            0.0, 0.0, 0.0, 0.0, 0, 0.0, min_iou, False,
            ("PATTERN_MISSING_REGION",), "PATTERN_MISSING_REGION",
        )

    b = _bounds_uniao(geoms + [_pts_geom(stitch_polylines_mm)])
    if b is None:
        return ShapeFidelity(
            0.0, 0.0, 0.0, 0.0, len(geoms), 0.0, min_iou, False,
            ("PATTERN_MISSING_REGION",), "PATTERN_MISSING_REGION",
        )
    x0, y0, x1, y1 = b
    pad = 2.0
    x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
    ppm = _PX_PER_MM
    nx = int(math.ceil((x1 - x0) * ppm))
    ny = int(math.ceil((y1 - y0) * ppm))
    if max(nx, ny) > _MAX_SIDE:
        ppm *= _MAX_SIDE / max(nx, ny)
        nx = int(math.ceil((x1 - x0) * ppm))
        ny = int(math.ceil((y1 - y0) * ppm))
    nx = max(4, nx); ny = max(4, ny)

    art_mask = _raster_poligonos(geoms, (x0, y0), ppm, (ny, nx))
    cov_mask = _raster_linhas(
        stitch_polylines_mm, (x0, y0), ppm, (ny, nx), _STROKE_MM
    )

    inter = np.logical_and(art_mask, cov_mask).sum()
    uni = np.logical_or(art_mask, cov_mask).sum()
    art_a = int(art_mask.sum())
    cov_a = int(cov_mask.sum())

    iou = float(inter / uni) if uni else 0.0
    precision = float(inter / cov_a) if cov_a else 0.0
    recall = float(inter / art_a) if art_a else 0.0
    unexpected = float((cov_a - inter) / cov_a) if cov_a else 0.0

    # regioes principais quase sem cobertura
    total_art = sum(g.area for g in geoms) or 1.0
    missing = 0
    for g in geoms:
        if g.area < total_art * _MAIN_REGION_FRAC:
            continue
        gm = _raster_poligonos([g], (x0, y0), ppm, (ny, nx))
        ga = int(gm.sum())
        if ga == 0:
            continue
        cov = np.logical_and(gm, cov_mask).sum() / ga
        if cov < 0.35:
            missing += 1

    # desvio de contorno aproximado (mm): |area_cob - area_art| espalhado no perimetro
    perim = sum(g.length for g in geoms) or 1.0
    boundary_dev = abs(cov_a - art_a) / ppm / ppm / perim

    status = "OK"
    if missing > 0:
        warns.append("PATTERN_MISSING_REGION")
        status = "PATTERN_MISSING_REGION"
    if unexpected > 0.35:
        warns.append("PATTERN_UNEXPECTED_COVERAGE")
    if iou < min_iou:
        warns.append("PATTERN_LOW_SHAPE_FIDELITY")
        if status == "OK":
            status = "LOW_SHAPE_FIDELITY"

    ok = iou >= min_iou and missing == 0

    return ShapeFidelity(
        iou=iou,
        precision=precision,
        recall=recall,
        boundary_mean_dev_mm=boundary_dev,
        missing_region_count=missing,
        unexpected_coverage_frac=unexpected,
        min_iou=min_iou,
        ok=ok,
        warnings=tuple(dict.fromkeys(warns)),
        status=status,
    )


def _pts_geom(polylines):
    from shapely.geometry import MultiPoint

    pts = [p for line in (polylines or []) for p in line]
    if not pts:
        return None
    try:
        return MultiPoint(pts)
    except Exception:  # noqa: BLE001
        return None
