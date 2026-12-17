"""Estimativa de espessura local e centerline (esqueleto) de regioes.

Nao gera satin — apenas mede e guarda dados que o satin usara depois.
Duas partes: larguras (rapido, distance transform) e centerline (mais caro,
so chamado quando a regiao e candidata a linha/satin).
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage
from shapely.geometry import MultiPolygon, Polygon
from skimage.measure import approximate_polygon
from skimage.morphology import skeletonize

RES_MAX = 240  # lado maior da regiao, em pixels de trabalho
PAD = 4  # borda de fundo em volta da forma (px) — essencial p/ o distance transform


def _rasterizar(geom: Polygon | MultiPolygon):
    minx, miny, maxx, maxy = geom.bounds
    w = max(maxx - minx, 1e-6)
    h = max(maxy - miny, 1e-6)
    mm_por_px = max(w, h) / RES_MAX
    nx = max(4, int(math.ceil(w / mm_por_px)) + 2 * PAD)
    ny = max(4, int(math.ceil(h / mm_por_px)) + 2 * PAD)

    from PIL import Image, ImageDraw

    img = Image.new("L", (nx, ny), 0)
    draw = ImageDraw.Draw(img)

    def desenhar(poly: Polygon) -> None:
        ext = [((x - minx) / mm_por_px + PAD, (y - miny) / mm_por_px + PAD) for x, y in poly.exterior.coords]
        draw.polygon(ext, fill=255)
        for anel in poly.interiors:
            hole = [((x - minx) / mm_por_px + PAD, (y - miny) / mm_por_px + PAD) for x, y in anel.coords]
            draw.polygon(hole, fill=0)

    if geom.geom_type == "Polygon":
        desenhar(geom)
    else:
        for p in geom.geoms:
            desenhar(p)

    mask = np.ascontiguousarray(np.array(img, dtype=np.uint8) > 127)
    return mask, mm_por_px, (minx, miny)


def larguras(geom: Polygon | MultiPolygon) -> dict:
    """min/median/max width em mm via distance transform. Rapido, sem esqueleto."""
    try:
        mask, mmpx, _ = _rasterizar(geom)
    except Exception:  # noqa: BLE001
        return {"min_width_mm": None, "median_width_mm": None, "max_width_mm": None}
    if mask.sum() < 6:
        return {"min_width_mm": None, "median_width_mm": None, "max_width_mm": None}

    dist = ndimage.distance_transform_edt(mask)
    # "cume" da distancia = eixo medio aproximado
    cume = dist[dist > 0.6 * dist.max()] if dist.max() > 0 else np.array([])
    if cume.size == 0:
        cume = dist[dist > 0]
    larg = np.sort(cume * 2.0 * mmpx)
    if larg.size == 0:
        return {"min_width_mm": None, "median_width_mm": None, "max_width_mm": None}
    return {
        "min_width_mm": round(float(larg[max(0, int(0.05 * len(larg)))]), 4),
        "median_width_mm": round(float(np.median(larg)), 4),
        "max_width_mm": round(float(2.0 * mmpx * dist.max()), 4),
    }


def _ordenar_esqueleto(skel: np.ndarray) -> list[tuple[int, int]] | None:
    ys, xs = np.where(skel)
    if len(xs) < 2:
        return None
    pts = set(zip(map(int, ys), map(int, xs)))

    def vizinhos(p):
        y, x = p
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    q = (y + dy, x + dx)
                    if q in pts:
                        yield q

    graus = {p: sum(1 for _ in vizinhos(p)) for p in pts}
    if any(g >= 3 for g in graus.values()):
        return None
    pontas = [p for p, g in graus.items() if g == 1]
    if len(pontas) == 2:
        inicio = pontas[0]
    elif len(pontas) == 0:
        inicio = next(iter(pts))
    else:
        return None

    caminho = [inicio]
    visitados = {inicio}
    atual = inicio
    while True:
        prox = [q for q in vizinhos(atual) if q not in visitados]
        if not prox:
            break
        atual = prox[0]
        visitados.add(atual)
        caminho.append(atual)
    if len(caminho) < 2 or len(visitados) < len(pts) * 0.6:
        return None
    return caminho


def _grau(pts: set, p: tuple[int, int]) -> int:
    y, x = p
    return sum(
        1
        for dy in (-1, 0, 1)
        for dx in (-1, 0, 1)
        if (dy or dx) and (y + dy, x + dx) in pts
    )


def podar_espinhos(skel: np.ndarray, mm_por_px: float, min_ramo_mm: float = 1.5) -> np.ndarray:
    """Remove ramos espurios curtos (ruido de skeletonize) com criterio FISICO em mm.

    Um ramo = caminho de uma ponta (grau 1) ate a juncao mais proxima (grau>=3).
    So poda se o ramo for mais curto que `min_ramo_mm` E terminar numa juncao
    (nunca remove um ramo estrutural que liga duas pontas)."""
    ys, xs = np.where(skel)
    pts = set(zip(map(int, ys), map(int, xs)))
    if len(pts) < 3:
        return skel
    limite_px = max(2.0, min_ramo_mm / max(mm_por_px, 1e-6))

    mudou = True
    passe = 0
    while mudou and passe < 8:
        mudou = False
        passe += 1
        pontas = [p for p in pts if _grau(pts, p) == 1]
        for ponta in pontas:
            if ponta not in pts:
                continue
            ramo = [ponta]
            atual = ponta
            anterior = None
            while True:
                y, x = atual
                viz = [
                    (y + dy, x + dx)
                    for dy in (-1, 0, 1)
                    for dx in (-1, 0, 1)
                    if (dy or dx) and (y + dy, x + dx) in pts and (y + dy, x + dx) != anterior
                ]
                if len(viz) != 1:
                    break  # chegou numa juncao (>=2) ou beco
                anterior, atual = atual, viz[0]
                if _grau(pts, atual) >= 3:
                    if len(ramo) <= limite_px:
                        for q in ramo:
                            pts.discard(q)
                        mudou = True
                    break
                ramo.append(atual)
                if _grau(pts, atual) == 1:
                    break  # ramo liga duas pontas -> estrutural, nao poda
    out = np.zeros_like(skel)
    for (y, x) in pts:
        out[y, x] = True
    return out


def _esqueleto_ramificado(skel: np.ndarray) -> bool:
    ys, xs = np.where(skel)
    pts = set(zip(map(int, ys), map(int, xs)))
    if len(pts) < 3:
        return False
    for (y, x) in pts:
        grau = sum(
            1
            for dy in (-1, 0, 1)
            for dx in (-1, 0, 1)
            if (dy or dx) and (y + dy, x + dx) in pts
        )
        if grau >= 3:
            return True
    return False


def centerline(geom: Polygon | MultiPolygon) -> dict:
    """Centerline (mm) + width_profile + skeleton_length. Caro — so p/ linha/satin."""
    vazio = {
        "centerline_mm": None,
        "width_profile": None,
        "skeleton_length_mm": 0.0,
        "branched": False,
    }
    try:
        mask, mmpx, (minx, miny) = _rasterizar(geom)
    except Exception:  # noqa: BLE001
        return vazio
    if mask.sum() < 8:
        return vazio

    skel = skeletonize(mask)
    # poda ramos espurios curtos (ruido de skeletonize) — criterio fisico em mm.
    # Nao toca em ramificacao estrutural (letras/monogramas podem ter branch real).
    skel = podar_espinhos(skel, mmpx, min_ramo_mm=1.5)
    dist = ndimage.distance_transform_edt(mask)
    branched = _esqueleto_ramificado(skel)
    ordem = _ordenar_esqueleto(skel)
    if ordem is None:
        return {**vazio, "branched": branched}

    cl_raw = np.array(
        [
            [(x - PAD + 0.5) * mmpx + minx, (y - PAD + 0.5) * mmpx + miny]
            for (y, x) in ordem
        ]
    )
    # tira a pixelacao do esqueleto (Douglas-Peucker) mantendo a forma
    cl_s = approximate_polygon(cl_raw, tolerance=max(0.25, mmpx * 1.2))
    if len(cl_s) < 2:
        cl_s = cl_raw[:: max(1, len(cl_raw) // 24)]
    cl = [[round(float(x), 4), round(float(y), 4)] for x, y in cl_s]
    # perfil de largura: reamostra pelo vertice mais proximo no esqueleto original
    wp = []
    for x, y in cl_s:
        j = int(np.argmin(np.abs(cl_raw[:, 0] - x) + np.abs(cl_raw[:, 1] - y)))
        yy, xx = ordem[j]
        wp.append(round(float(dist[yy, xx] * 2.0 * mmpx), 4))
    comp = sum(
        math.hypot(cl[i + 1][0] - cl[i][0], cl[i + 1][1] - cl[i][1])
        for i in range(len(cl) - 1)
    )
    return {
        "centerline_mm": cl,
        "width_profile": wp,
        "skeleton_length_mm": round(comp, 4),
        "branched": branched,
    }
