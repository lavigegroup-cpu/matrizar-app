"""Etapa H: segmentacao em regioes coerentes por cor (connected components)."""
from __future__ import annotations

import numpy as np
from scipy import ndimage

ESTRUTURA_8 = np.ones((3, 3), dtype=bool)


def componentes_por_cor(labels: np.ndarray) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """A partir do mapa de indices de cor (-1 = transparente), gera componentes 8-conexos.

    Retorna (comp_map HxW int32 com 0 = fundo, lista de (comp_id, color_index)).
    """
    comp_map = np.zeros(labels.shape, dtype=np.int32)
    info: list[tuple[int, int]] = []
    proximo = 1
    n_cores = int(labels.max()) + 1 if labels.size and labels.max() >= 0 else 0
    for cor in range(n_cores):
        mask = labels == cor
        if not mask.any():
            continue
        rotulado, n = ndimage.label(mask, structure=ESTRUTURA_8)
        for k in range(1, n + 1):
            comp_map[rotulado == k] = proximo
            info.append((proximo, cor))
            proximo += 1
    return comp_map, info


def contar_buracos(mask_componente: np.ndarray) -> int:
    """Numero de buracos = componentes de fundo totalmente cercados."""
    inv = ~mask_componente
    rotulado, n = ndimage.label(inv, structure=ndimage.generate_binary_structure(2, 1))
    if n == 0:
        return 0
    # rotulos que tocam a borda sao "fora", nao contam como buraco
    borda = set(np.unique(np.concatenate([
        rotulado[0, :], rotulado[-1, :], rotulado[:, 0], rotulado[:, -1],
    ])))
    borda.discard(0)
    return int(max(0, n - len(borda)))
