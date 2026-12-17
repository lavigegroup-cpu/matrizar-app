"""Etapas 4 e 5: analise inicial deterministica + classificacao de complexidade."""
from __future__ import annotations

import numpy as np
from scipy import ndimage
from skimage.color import rgb2gray
from skimage.filters import sobel

from . import color as colormod
from .image_processing import denoise, detectar_fundo
from .types import AnaliseImagem, Complexidade


def _luminancia(rgba: np.ndarray) -> np.ndarray:
    return rgb2gray(rgba[:, :, :3].astype(np.float32) / 255.0)


def analisar(rgba_original: np.ndarray, rgba_norm: np.ndarray) -> AnaliseImagem:
    oh, ow = rgba_original.shape[:2]
    # analise usa uma copia suavizada para nao contar franja de antialiasing como detalhe
    suave = denoise(rgba_norm, strength=1.0)
    m = colormod.mascara_opaca(suave)

    lum = _luminancia(suave)
    contraste = float(lum[m].std()) if m.any() else 0.0

    bordas = sobel(lum)
    edge_density = float((bordas[m] > 0.12).mean()) if m.any() else 0.0

    detected = colormod.contar_cores_aprox(suave)

    # fracao da cor dominante (quanto maior, mais "chapada" a arte)
    dominante_frac = 0.0
    if m.any():
        rgb = suave[:, :, :3][m]
        q = (rgb >> 4) << 4
        _, cont = np.unique(q.reshape(-1, 3), axis=0, return_counts=True)
        dominante_frac = float(cont.max() / cont.sum())

    # estimativa de pequenas regioes: quantiza em 6, erode 1px (mata franja) e conta ilhas
    labels, _, _ = colormod.reduzir_cores(suave, 6)
    pequenas = 0
    total = suave.shape[0] * suave.shape[1]
    limite = max(12, total * 0.0016)
    n_cores = int(labels.max()) + 1 if labels.size and labels.max() >= 0 else 0
    for cor in range(n_cores):
        nucleo = ndimage.binary_erosion(labels == cor, iterations=1)
        rot, n = ndimage.label(nucleo)
        if n == 0:
            continue
        tam = np.asarray(ndimage.sum(np.ones_like(rot), rot, index=range(1, n + 1)))
        pequenas += int(np.count_nonzero((tam > 3) & (tam < limite)))

    tem_fundo, _, _ = detectar_fundo(rgba_norm)
    tem_alpha = bool(rgba_original[:, :, 3].min() < 250)

    complexity_score = float(
        np.clip(
            0.4 * min(detected / 12.0, 1.0)
            + 0.4 * min(edge_density / 0.18, 1.0)
            + 0.2 * (1.0 - dominante_frac),
            0.0,
            1.0,
        )
    )

    return AnaliseImagem(
        original_width=ow,
        original_height=oh,
        aspect_ratio=ow / oh if oh else 1.0,
        detected_colors=detected,
        has_transparency=tem_alpha,
        contrast=float(np.clip(contraste / 0.35, 0.0, 1.0)),
        complexity_score=complexity_score,
        has_background=bool(tem_fundo or tem_alpha),
        small_regions_estimate=int(pequenas),
        edge_density=float(np.clip(edge_density, 0.0, 1.0)),
    )


def classificar(a: AnaliseImagem) -> Complexidade:
    if a.detected_colors >= 12 and a.edge_density > 0.14 and a.complexity_score > 0.7:
        return "photo_like"
    if a.detected_colors >= 9 or a.edge_density > 0.16 or a.small_regions_estimate > 90:
        return "complex"
    if a.detected_colors >= 5 or a.edge_density > 0.09 or a.small_regions_estimate > 25:
        return "medium"
    return "simple"
