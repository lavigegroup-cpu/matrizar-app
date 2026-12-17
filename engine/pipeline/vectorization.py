"""Etapas I-J: contornos limpos e vetorizacao (poligono simplificado) por regiao."""
from __future__ import annotations

import numpy as np
from skimage.measure import approximate_polygon, find_contours
from shapely.geometry import Polygon
from shapely.validation import make_valid

# tolerancia de simplificacao (px) por nivel
TOLERANCIA = {"leve": 1.0, "recomendada": 2.0, "forte": 3.5}


def contorno_externo(mask: np.ndarray) -> np.ndarray | None:
    """Maior contorno externo de uma mascara booleana, em coordenadas (x, y)."""
    padded = np.pad(mask.astype(float), 1, mode="constant")
    contornos = find_contours(padded, level=0.5)
    if not contornos:
        return None
    maior = max(contornos, key=len)
    # find_contours devolve (row, col) = (y, x); tira o padding
    pts = np.column_stack([maior[:, 1] - 1, maior[:, 0] - 1])
    return pts


def poligonos_buracos(mask: np.ndarray, nivel: str) -> list[list[list[float]]]:
    """Contornos simplificados dos buracos (fundo cercado) de uma mascara."""
    from scipy import ndimage

    inv = ~mask
    rot, n = ndimage.label(inv, structure=ndimage.generate_binary_structure(2, 1))
    if n == 0:
        return []
    borda = set(np.unique(np.concatenate([rot[0, :], rot[-1, :], rot[:, 0], rot[:, -1]])))
    borda.discard(0)
    buracos: list[list[list[float]]] = []
    for k in range(1, n + 1):
        if k in borda:
            continue
        sub = rot == k
        if sub.sum() < 6:
            continue
        pts = contorno_externo(sub)
        poly = simplificar(pts, nivel)
        if poligono_valido(poly):
            buracos.append(poly)
    return buracos


def simplificar(pts: np.ndarray, nivel: str) -> list[list[float]]:
    if pts is None or len(pts) < 4:
        return []
    tol = TOLERANCIA.get(nivel, 2.0)
    aprox = approximate_polygon(pts, tolerance=tol)
    if len(aprox) < 4:
        aprox = pts[:: max(1, len(pts) // 24)]
    poly = [[round(float(x), 2), round(float(y), 2)] for x, y in aprox]
    if len(poly) >= 2 and poly[0] != poly[-1]:
        poly.append(poly[0])
    return poly


def poligono_valido(poly: list[list[float]]) -> bool:
    if len(poly) < 4:
        return False
    try:
        g = Polygon(poly)
        if not g.is_valid:
            g = make_valid(g)
        return g.area > 0
    except Exception:  # noqa: BLE001
        return False


def complexidade_forma(area: float, perimetro: float) -> float:
    """Razao isoperimetrica normalizada: 0 = circulo perfeito, ~1 = muito recortado."""
    if area <= 0 or perimetro <= 0:
        return 0.0
    ratio = (perimetro * perimetro) / (4.0 * np.pi * area)
    return float(np.clip((ratio - 1.0) / 6.0, 0.0, 1.0))
