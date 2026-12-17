"""Etapa G + montagem das regioes: limpeza de ilhas pequenas e ProcessedArtwork."""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from .segmentation import ESTRUTURA_8, componentes_por_cor, contar_buracos
from .types import ProcessedArtwork, Regiao
from .vectorization import (
    complexidade_forma,
    contorno_externo,
    poligono_valido,
    poligonos_buracos,
    simplificar,
)


def limpar_ilhas(labels: np.ndarray, area_min: int) -> tuple[np.ndarray, int]:
    """Dissolve componentes menores que `area_min` na cor majoritaria da vizinhanca.

    So mexe no mapa de labels (processed) — nunca no original. Retorna (labels, removidas).
    """
    labels = labels.copy()
    comp_map, info = componentes_por_cor(labels)
    removidas = 0
    for comp_id, _cor in info:
        mask = comp_map == comp_id
        if mask.sum() >= area_min:
            continue
        borda = ndimage.binary_dilation(mask, structure=ESTRUTURA_8) & ~mask
        vizinhos = labels[borda]
        vizinhos = vizinhos[vizinhos >= 0]
        if vizinhos.size:
            nova_cor = np.bincount(vizinhos).argmax()
        else:
            nova_cor = -1  # vira transparente se isolada
        labels[mask] = nova_cor
        removidas += 1
    return labels, removidas


def _papel(area: int, bbox: tuple[int, int, int, int], img_area: int) -> str:
    _, _, w, h = bbox
    menor = min(w, h)
    preenchimento = area / max(1, w * h)
    if menor <= 3 or (menor <= 6 and preenchimento < 0.55):
        return "line"
    if menor <= 14 and preenchimento < 0.7:
        return "narrow_region"
    if area < img_area * 0.002:
        return "narrow_region"
    return "filled_region"


def montar_artwork(
    rgba_quant: np.ndarray,
    labels: np.ndarray,
    paleta: list[str],
    nivel_simplificacao: str,
    background_removed: bool,
) -> ProcessedArtwork:
    h, w = labels.shape
    img_area = h * w
    comp_map, info = componentes_por_cor(labels)

    regioes: list[Regiao] = []
    rid = 1
    for comp_id, cor_idx in sorted(info, key=lambda t: t[0]):
        mask = comp_map == comp_id
        area = int(mask.sum())
        if area < 4:
            continue
        ys, xs = np.where(mask)
        x0, y0 = int(xs.min()), int(ys.min())
        bbox = (x0, y0, int(xs.max() - x0 + 1), int(ys.max() - y0 + 1))

        pts = contorno_externo(mask)
        poly = simplificar(pts, nivel_simplificacao)
        if not poligono_valido(poly):
            poly = []
        buracos = poligonos_buracos(mask, nivel_simplificacao) if poly else []
        perimetro = 0.0
        if len(poly) >= 2:
            p = np.asarray(poly)
            perimetro = float(np.sqrt(((p[1:] - p[:-1]) ** 2).sum(axis=1)).sum())

        cplx = complexidade_forma(area, perimetro)
        cor_hex = paleta[cor_idx] if 0 <= cor_idx < len(paleta) else "#000000"
        regioes.append(
            Regiao(
                id=rid,
                color=cor_hex,
                area=area,
                bounding_box=bbox,
                holes=contar_buracos(mask),
                complexity=cplx,
                polygon=poly,
                hole_polygons=buracos,
                suggested_role=_papel(area, bbox, img_area),  # type: ignore[arg-type]
            )
        )
        rid += 1

    regioes.sort(key=lambda r: r.area, reverse=True)
    for i, r in enumerate(regioes, start=1):
        r.id = i

    return ProcessedArtwork(
        width=w,
        height=h,
        palette=paleta,
        regions=regioes,
        background_removed=background_removed,
        simplification_level=nivel_simplificacao,  # type: ignore[arg-type]
    )
