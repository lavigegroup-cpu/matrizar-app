"""SatinGenerator: NARROW_REGION + centerline -> coluna satin (STITCH commands).

Se a geometria for ambigua (centerline ruim, branch, hole, largura impossivel,
canto extremo) NAO gera — devolve warnings e o objeto fica PENDING.
"""
from __future__ import annotations

import math

from ..commands import CommandType, EmbroideryCommand
from ..geometry import StitchPoint
from .centerline import preparar_centerline, reamostrar_centerline
from .corners import classificar_cantos, leque_no_canto
from .estimate import pre_estimar
from .geometry import comprimentos_acumulados
from .pairing import SatinPair, construir_pares, curvaturas_centerline
from .rails import detectar_rail_crossing, extrair_rails
from .routing import gerar_zigzag
from .entry_exit import lados_do_percurso, resolver_start_side
from .types import SatinRequest, SatinResult
from .width import avaliar, detectar_taper, perfil

BLOQUEIO = {
    "SATIN_CENTERLINE_INVALID",
    "SATIN_BRANCHED_CENTERLINE",
    "SATIN_HOLE_AMBIGUOUS",
    "SATIN_TOO_NARROW",
    "SATIN_TOO_WIDE",
    "SATIN_SHARP_TURN_UNSUPPORTED",
    "SATIN_STITCH_LIMIT_EXCEEDED",
    "SATIN_TIP_TOO_SHARP",
    "SATIN_STITCH_TOO_LONG",
}


def _vazio(motivos: list[str]) -> SatinResult:
    return SatinResult(
        commands=[], points=[], stitch_count=0, pair_count=0,
        width_min_mm=0.0, width_avg_mm=0.0, width_max_mm=0.0, spacing_mm=0.0,
        split_count=0, path_length_mm=0.0,
        entry_point_mm=[0.0, 0.0], exit_point_mm=[0.0, 0.0],
        start_side="left", end_side="left", curve_adjustments=0,
        taper_start=False, taper_end=False, rails={"left": [], "right": []},
        warnings=sorted(set(motivos)), metadata={"degenerate": True},
    )


def generate_satin(req: SatinRequest) -> SatinResult:
    s = req.settings
    poly = req.polygon

    if req.branched:
        return _vazio(["SATIN_BRANCHED_CENTERLINE"])

    cl, motivo = preparar_centerline(req.centerline_mm, poly, s.epsilon_mm)
    if cl is None:
        return _vazio([motivo or "SATIN_CENTERLINE_INVALID"])

    if req.reverse:
        cl = list(reversed(cl))

    est, w_est = pre_estimar(cl, s)
    if w_est:
        return _vazio(w_est)

    kvert = curvaturas_centerline(cl)
    posicoes = reamostrar_centerline(cl, s, kvert)
    pares, w_pair = construir_pares(cl, posicoes, poly, s)
    swaps = w_pair.count("__swap__")
    warnings = [x for x in w_pair if x != "__swap__"]
    if len(pares) < 2:
        return _vazio(warnings or ["SATIN_CENTERLINE_INVALID"])

    # se muitos pares tocam um buraco, a coluna e ambigua -> nao gera
    if sum(1 for p in pares if p.touched_hole) > max(1, len(pares) // 6):
        return _vazio(["SATIN_HOLE_AMBIGUOUS"])

    # largura
    warnings += avaliar(pares, s)
    taper_start, taper_end = detectar_taper(pares, s)

    # cantos
    cantos, agudos = classificar_cantos(pares, s)
    if agudos:
        warnings.append("SATIN_SHARP_TURN_UNSUPPORTED")

    if BLOQUEIO & set(warnings):
        return _vazio(warnings)

    # adensa curvas moderadas com leque (do fim para o inicio p/ nao baguncar indices)
    curve_adj = 0
    for idx in sorted(cantos, reverse=True):
        extra = leque_no_canto(pares, idx, extra=2)
        if extra and extra != [pares[idx]]:
            pares[idx + 1 : idx + 1] = extra
            curve_adj += len(extra)

    # taper: reduz pares perto de uma ponta afunilada
    if taper_start:
        pares = _reduzir_taper(pares, ponta="inicio", s=s)
    if taper_end:
        pares = _reduzir_taper(pares, ponta="fim", s=s)
    if len(pares) < 2:
        return _vazio(["SATIN_TIP_TOO_SHARP"])

    # rail crossing — poucos cruzamentos isolados (cantos) sao tolerados; muitos bloqueiam
    cruz = detectar_rail_crossing(pares)
    if cruz > max(2, len(pares) // 6):
        return _vazio(["SATIN_RAIL_CROSSING"])
    if cruz > 0:
        warnings.append("SATIN_RAIL_CROSSING")

    left_first = resolver_start_side(pares, req.start_side, req.previous_position_mm)
    pts_xy, split_count, w_route = gerar_zigzag(pares, s, left_first)
    warnings += w_route
    if len(pts_xy) < 2:
        return _vazio(warnings or ["SATIN_CENTERLINE_INVALID"])
    if "SATIN_STITCH_TOO_LONG" in warnings:
        return _vazio(["SATIN_STITCH_TOO_LONG"])

    points = [StitchPoint(float(x), float(y)) for x, y in pts_xy]
    from .validation import estatisticas, validar_satin

    warnings += validar_satin(points, poly, s, cruz)
    if BLOQUEIO & set(warnings):
        return _vazio(warnings)

    stats = estatisticas(points)
    wp = perfil(pares)
    path_len = sum(points[i].distance_to(points[i + 1]) for i in range(len(points) - 1))
    start_side, end_side = lados_do_percurso(pares, left_first)

    commands: list[EmbroideryCommand] = [
        EmbroideryCommand(CommandType.JUMP, x_mm=points[0].x_mm, y_mm=points[0].y_mm,
                          thread_color_id=req.thread_color_id, object_id=req.object_id)
    ]
    for p in points:
        commands.append(
            EmbroideryCommand(CommandType.STITCH, x_mm=p.x_mm, y_mm=p.y_mm,
                              thread_color_id=req.thread_color_id, object_id=req.object_id)
        )

    return SatinResult(
        commands=commands,
        points=points,
        stitch_count=len(points),
        pair_count=len(pares),
        width_min_mm=wp["min"],
        width_avg_mm=wp["avg"],
        width_max_mm=wp["max"],
        spacing_mm=s.spacing_mm,
        split_count=split_count,
        path_length_mm=path_len,
        entry_point_mm=[points[0].x_mm, points[0].y_mm],
        exit_point_mm=[points[-1].x_mm, points[-1].y_mm],
        start_side=start_side,
        end_side=end_side,
        curve_adjustments=curve_adj + swaps,
        taper_start=taper_start,
        taper_end=taper_end,
        rails=extrair_rails(pares),
        warnings=sorted(set(warnings)),
        metadata={
            "min_stitch_mm": round(stats["min"], 4),
            "avg_stitch_mm": round(stats["avg"], 4),
            "max_stitch_mm": round(stats["max"], 4),
            "swaps_evitados": swaps,
            "reversed": req.reverse,
        },
    )


def _reduzir_taper(pares: list[SatinPair], ponta: str, s) -> list[SatinPair]:
    """Remove pares consecutivos com largura abaixo do limiar numa das pontas."""
    limiar = s.min_width_mm * s.taper_width_frac
    if ponta == "inicio":
        i = 0
        while i < len(pares) - 2 and pares[i].width_mm < limiar:
            i += 1
        return pares[i:]
    j = len(pares) - 1
    while j > 1 and pares[j].width_mm < limiar:
        j -= 1
    return pares[: j + 1]
