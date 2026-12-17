"""Analise visual/tecnica da sequencia simulada (spec 33-40). So reporta — nao bloqueia."""
from __future__ import annotations

import math

MICROSTITCH_MM = 0.6
LONG_STITCH_MM = 7.5
LONG_JUMP_MM = 25.0
DENSITY_CELL_MM = 3.0


def _grid_densidade(pontos, bounds):
    x0, y0, w, h = bounds
    if w <= 0 or h <= 0 or not pontos:
        return {"max_penetrations_per_cell": 0, "avg_penetrations": 0.0,
                "hotspot_count": 0, "cell_mm": DENSITY_CELL_MM, "cells": []}
    nx = max(1, int(math.ceil(w / DENSITY_CELL_MM)))
    ny = max(1, int(math.ceil(h / DENSITY_CELL_MM)))
    grid = [[0] * nx for _ in range(ny)]
    for x, y in pontos:
        cx = min(nx - 1, max(0, int((x - x0) / DENSITY_CELL_MM)))
        cy = min(ny - 1, max(0, int((y - y0) / DENSITY_CELL_MM)))
        grid[cy][cx] += 1
    valores = [v for linha in grid for v in linha if v > 0]
    if not valores:
        return {"max_penetrations_per_cell": 0, "avg_penetrations": 0.0,
                "hotspot_count": 0, "cell_mm": DENSITY_CELL_MM, "cells": []}
    mx = max(valores)
    avg = sum(valores) / len(valores)
    limite = max(avg * 2.2, avg + 6)
    hot = sum(1 for v in valores if v >= limite)
    # niveis relativos ao proprio pattern (baixa/normal/alta/muito alta)
    cells = []
    for cy in range(ny):
        for cx in range(nx):
            v = grid[cy][cx]
            if v == 0:
                continue
            if v >= limite:
                nivel = "muito_alta"
            elif v >= avg * 1.5:
                nivel = "alta"
            elif v >= avg * 0.6:
                nivel = "normal"
            else:
                nivel = "baixa"
            cells.append([cx, cy, v, nivel])
    return {
        "max_penetrations_per_cell": mx,
        "avg_penetrations": round(avg, 2),
        "hotspot_count": hot,
        "cell_mm": DENSITY_CELL_MM,
        "grid_size": [nx, ny],
        "cells": cells,
    }


def analisar(events, contadores, bounds, palette, objetos_meta):
    stitch_pts = []
    seg_top = []
    seg_under = []
    jumps = []
    for ev in events:
        if ev.type == "STITCH" and ev.to is not None:
            stitch_pts.append(ev.to)
            d = ev.metadata.get("d", 0.0)
            (seg_under if ev.layer == "underlay" else seg_top).append(d)
        elif ev.type == "JUMP":
            jumps.append(ev.metadata.get("d", 0.0))

    micro_top = sum(1 for d in seg_top if 0 < d < MICROSTITCH_MM)
    micro_under = sum(1 for d in seg_under if 0 < d < MICROSTITCH_MM)
    long_top = sum(1 for d in seg_top if d > LONG_STITCH_MM)
    long_under = sum(1 for d in seg_under if d > LONG_STITCH_MM)

    dens = _grid_densidade(stitch_pts, bounds)

    # clusters de microstitch: janelas de 8 stitches com >=5 micro
    cluster = 0
    janela = []
    for d in seg_top:
        janela.append(1 if 0 < d < MICROSTITCH_MM else 0)
        if len(janela) > 8:
            janela.pop(0)
        if sum(janela) >= 5:
            cluster += 1

    cores_usadas = sorted({ev.thread_color_id for ev in events
                           if ev.thread_color_id is not None})
    obj_por_cor: dict[int, int] = {}
    for m in objetos_meta:
        obj_por_cor[m["thread_color_id"]] = obj_por_cor.get(m["thread_color_id"], 0) + 1

    return {
        "microstitch": {
            "top": micro_top, "underlay": micro_under, "threshold_mm": MICROSTITCH_MM,
            "cluster_count": cluster,
        },
        "long_stitch": {
            "top": long_top, "underlay": long_under, "threshold_mm": LONG_STITCH_MM,
            "max_top_mm": round(max(seg_top), 3) if seg_top else 0.0,
        },
        "jumps": {
            "count": len(jumps),
            "longest_mm": round(max(jumps), 3) if jumps else 0.0,
            "avg_mm": round(sum(jumps) / len(jumps), 3) if jumps else 0.0,
            "distance_mm": round(sum(jumps), 3),
            "long_jump_count": sum(1 for d in jumps if d > LONG_JUMP_MM),
            "threshold_mm": LONG_JUMP_MM,
        },
        "colors": {
            "colors_used": cores_usadas,
            "color_changes": contadores["color_change"],
            "objects_per_color": obj_por_cor,
        },
        "density": dens,
        "needle_penetration_map": {
            "max_penetrations_per_cell": dens["max_penetrations_per_cell"],
            "avg_penetrations": dens["avg_penetrations"],
            "hotspot_count": dens["hotspot_count"],
        },
        "repeated_points": _pontos_repetidos(stitch_pts),
    }


def _pontos_repetidos(pts) -> int:
    reps = 0
    ant = None
    for p in pts:
        if ant is not None and math.hypot(p[0] - ant[0], p[1] - ant[1]) < 0.05:
            reps += 1
        ant = p
    return reps


def warnings_de_analise(a: dict) -> list[str]:
    w: list[str] = []
    if a["microstitch"]["cluster_count"] > 0:
        w.append("SIMULATION_MICROSTITCH_CLUSTER")
    if a["long_stitch"]["top"] > 0:
        w.append("SIMULATION_LONG_STITCH")
    if a["jumps"]["long_jump_count"] > 0:
        w.append("SIMULATION_LONG_JUMP")
    if a["density"]["hotspot_count"] > 0:
        w.append("SIMULATION_EXCESSIVE_DENSITY")
        w.append("SIMULATION_OVERLAP_HOTSPOT")
    if a["colors"]["color_changes"] > max(6, len(a["colors"]["colors_used"]) + 3):
        w.append("SIMULATION_EXCESSIVE_COLOR_CHANGES")
    return w
