"""Mapeamento de cor RGB -> paleta de fio (PEC/PES e Janome/JEF). Deterministico.

Distancia RGB euclidiana simples. As tabelas vem do pyembroidery (EmbThreadPec /
EmbThreadJef) — nosso pattern.palette continua sendo a fonte de verdade.
"""
from __future__ import annotations

import math
from functools import lru_cache

from pyembroidery import EmbThreadJef, EmbThreadPec


def _rgb_de_thread(t) -> tuple[int, int, int]:
    return (t.get_red(), t.get_green(), t.get_blue())


@lru_cache(maxsize=1)
def _jef_set():
    return [
        (_rgb_de_thread(t), getattr(t, "catalog_number", None) or str(i), t.description)
        for i, t in enumerate(EmbThreadJef.get_thread_set())
        if t is not None
    ]


@lru_cache(maxsize=1)
def _pec_set():
    return [
        (_rgb_de_thread(t), i, t.description)
        for i, t in enumerate(EmbThreadPec.get_thread_set())
        if t is not None
    ]


def _dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _mais_proximo(rgb, tabela):
    melhor_i = 0
    melhor_d = float("inf")
    for i, (trgb, cat, desc) in enumerate(tabela):
        d = _dist(rgb, trgb)
        if d < melhor_d:
            melhor_d = d
            melhor_i = i
    trgb, cat, desc = tabela[melhor_i]
    return {
        "index": melhor_i,
        "catalog": cat,
        "description": desc,
        "mapped_rgb": list(trgb),
        "color_distance": round(melhor_d, 2),
    }


def nearest_jef_thread_color(rgb: tuple[int, int, int]) -> dict:
    m = _mais_proximo(tuple(rgb), _jef_set())
    m["original_rgb"] = list(rgb)
    return m


def nearest_pec_thread_color(rgb: tuple[int, int, int]) -> dict:
    m = _mais_proximo(tuple(rgb), _pec_set())
    m["original_rgb"] = list(rgb)
    return m


def hex_para_rgb(h: str) -> tuple[int, int, int]:
    h = (h or "#000000").lstrip("#")
    if len(h) != 6:
        return (0, 0, 0)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
