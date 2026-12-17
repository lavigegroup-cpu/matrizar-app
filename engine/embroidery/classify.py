"""Classificacao geometrica deterministica das regioes.

Nao toma decisoes irreversiveis — apenas rotula. O planejamento real vem depois.

Regra central (revisao 2026-08): a escolha fill x satin depende da **largura fisica
do traco**, nunca so de area absoluta, aspect ratio do bounding box ou complexidade
isoperimetrica. Uma curva de letra (C/G) tem bbox quase quadrado e area grande mas
largura ~2 mm -> e satin, nao tatami.
"""
from __future__ import annotations

from enum import Enum

from shapely.geometry import MultiPolygon, Polygon

from .geometry import contorno_complexidade, metricas
from .thickness import centerline, larguras


class GeoClass(str, Enum):
    LINE_CANDIDATE = "LINE_CANDIDATE"
    NARROW_REGION = "NARROW_REGION"
    FILLED_REGION = "FILLED_REGION"
    TOO_SMALL = "TOO_SMALL"
    TOO_COMPLEX = "TOO_COMPLEX"
    UNKNOWN = "UNKNOWN"


STRATEGY_POR_CLASSE = {
    GeoClass.LINE_CANDIDATE: "running_candidate",
    GeoClass.NARROW_REGION: "satin_candidate",
    GeoClass.FILLED_REGION: "fill_candidate",
    GeoClass.TOO_SMALL: "skip",
    GeoClass.TOO_COMPLEX: "fill_candidate",
    GeoClass.UNKNOWN: "unplanned",
}

ROLE_POR_CLASSE = {
    GeoClass.LINE_CANDIDATE: "line",
    GeoClass.NARROW_REGION: "narrow_region",
    GeoClass.FILLED_REGION: "filled_region",
    GeoClass.TOO_SMALL: "unknown",
    GeoClass.TOO_COMPLEX: "filled_region",
    GeoClass.UNKNOWN: "unknown",
}


def _cl_vazio() -> dict:
    return {
        "centerline_mm": None,
        "width_profile": None,
        "skeleton_length_mm": 0.0,
        "branched": False,
    }


def analisar_regiao(geom: Polygon | MultiPolygon, params: dict) -> dict:
    """Metricas + espessura + classificacao. Sempre mede a largura fisica do traco."""
    m = metricas(geom)
    complexidade = contorno_complexidade(m["area_mm2"], m["perimeter_mm"])

    min_feature = float(params.get("min_feature_mm", 1.0))
    line_max_w = float(params.get("line_max_width_mm", 1.4))
    narrow_max_w = float(params.get("narrow_max_width_mm", 6.0))
    satin_hard_max_w = float(params.get("satin_hard_max_width_mm", 9.0))
    complex_limite = float(params.get("contour_complexity_limit", 0.9))

    area = m["area_mm2"]

    # regiao claramente minuscula -> TOO_SMALL
    if area < min_feature * min_feature:
        lw = larguras(geom)
        return _montar(m, lw, _cl_vazio(), complexidade, GeoClass.TOO_SMALL)

    # SEMPRE mede a espessura (distance transform, barato). A decisao fill x satin
    # depende disto — nao ha mais fast-path por tamanho de bbox.
    lw = larguras(geom)
    maxw = lw["max_width_mm"]
    medw = lw["median_width_mm"]

    # centerline sempre que a regiao PODE ser uma fita compativel com satin
    # (largura mediana <= limite duro de satin), independente do aspect do bbox.
    quer_centerline = (medw is not None and medw <= satin_hard_max_w * 1.05) or (
        maxw is not None and maxw <= line_max_w * 1.6
    )
    cl = centerline(geom) if quer_centerline else _cl_vazio()

    classe = _classificar(
        m, lw, cl, complexidade,
        min_feature, line_max_w, narrow_max_w, satin_hard_max_w, complex_limite,
    )
    return _montar(m, lw, cl, complexidade, classe)


def _fita_coerente(m: dict, lw: dict, cl: dict) -> bool:
    """A regiao e uma fita: largura ~estavel ao longo de um caminho coerente?

    Criterio geometrico: area ~ comprimento_do_esqueleto * largura_mediana, e a
    largura nao explode em nenhum ponto. Curvas de letra (C/G) passam; blocos nao.
    """
    medw = lw["median_width_mm"]
    skel = cl.get("skeleton_length_mm") or 0.0
    if not cl.get("centerline_mm") or medw is None or medw <= 0 or skel <= 0:
        return False
    area_prevista = skel * medw
    if area_prevista <= 0:
        return False
    r = m["area_mm2"] / area_prevista
    if not (0.45 <= r <= 1.9):
        return False
    maxw = lw["max_width_mm"]
    if maxw is not None and maxw > medw * 3.0:
        return False
    return True


def _classificar(
    m, lw, cl, complexidade,
    min_feature, line_max_w, narrow_max_w, satin_hard_max_w, complex_limite,
) -> GeoClass:
    area = m["area_mm2"]
    maxw = lw["max_width_mm"]
    medw = lw["median_width_mm"]
    tem_cl = bool(cl["centerline_mm"])
    fita = _fita_coerente(m, lw, cl)
    aspect_extremo = m["aspect_ratio"] >= 2.2 or m["aspect_ratio"] <= 0.45

    # linha fina de verdade
    if maxw is not None and maxw <= line_max_w and tem_cl:
        return GeoClass.LINE_CANDIDATE

    # FITA / TRACO ESTREITO -> satin. Chave = LARGURA FISICA (mm), nao area/aspect.
    # Uma haste ou curva de letra continua satin de 30 a 100 mm ate a largura
    # fisica passar do limite duro de satin.
    if (
        medw is not None
        and medw <= satin_hard_max_w
        and (fita or tem_cl or aspect_extremo)
    ):
        return GeoClass.NARROW_REGION

    # "detalhada demais" (fill dividido/pesado) SO quando NAO e uma fita fina:
    # precisa ser larga de verdade (largura de area, nao de traco).
    largura_de_area = medw is None or medw > narrow_max_w
    if (
        largura_de_area
        and complexidade > complex_limite
        and area > (min_feature * min_feature) * 40
    ):
        return GeoClass.TOO_COMPLEX

    if area >= min_feature * min_feature:
        return GeoClass.FILLED_REGION
    return GeoClass.UNKNOWN


def _montar(m, lw, cl, complexidade, classe: GeoClass) -> dict:
    return {
        "area_mm2": round(m["area_mm2"], 4),
        "perimeter_mm": round(m["perimeter_mm"], 4),
        "width_mm": round(m["width_mm"], 4),
        "height_mm": round(m["height_mm"], 4),
        "aspect_ratio": round(m["aspect_ratio"], 4),
        "compactness": round(m["compactness"], 4),
        "hole_count": m["hole_count"],
        "component_count": m["component_count"],
        "contour_complexity": round(complexidade, 4),
        "min_width_mm": lw["min_width_mm"],
        "median_width_mm": lw["median_width_mm"],
        "max_width_mm": lw["max_width_mm"],
        "skeleton_length_mm": cl["skeleton_length_mm"],
        "centerline_mm": cl["centerline_mm"],
        "centerline_branched": cl.get("branched", False),
        "width_profile": cl["width_profile"],
        "classification": classe.value,
    }
