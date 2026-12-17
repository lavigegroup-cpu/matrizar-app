"""RunningStitchGenerator: geometria linear + parametros -> sequencia de pontos coerente."""
from __future__ import annotations

import math

from ..commands import CommandType, EmbroideryCommand
from ..geometry import StitchPoint
from .closed_path import preparar_fechado
from .corners import detectar_cantos, posicoes_obrigatorias
from .curvature import curvatura_por_vertice, janela_suavizada, resumo
from .entry_exit import escolher_indice
from .geometry import (
    comprimentos_acumulados,
    finito,
    limpar_caminho,
    reverter,
)
from .resample import reamostrar
from .types import (
    EntryStrategy,
    RunningStitchRequest,
    RunningStitchResult,
    RunKind,
)
from .validation import (
    avisos_de_comprimento,
    desvio_do_caminho,
    estatisticas,
)


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _resultado_degenerado(closed: bool, motivo: str) -> RunningStitchResult:
    return RunningStitchResult(
        points=[], commands=[], path_length_mm=0.0, stitch_count=0,
        min_actual_length_mm=0.0, max_actual_length_mm=0.0, avg_actual_length_mm=0.0,
        p50_length_mm=0.0, p95_length_mm=0.0,
        entry_point_mm=[0.0, 0.0], exit_point_mm=[0.0, 0.0],
        seam_index=None, seam_strategy=None,
        max_curvature=0.0, avg_curvature=0.0, adaptive_points_added=0,
        sharp_corner_count=0, max_path_deviation_mm=0.0, mean_path_deviation_mm=0.0,
        closed=closed, warnings=[motivo], metadata={"degenerate": True},
    )


def generate_running(req: RunningStitchRequest) -> RunningStitchResult:
    s = req.settings
    if not finito(req.path_mm):
        raise ValueError("path_nao_finito")

    preserva_deg = min(25.0, s.corner_angle_threshold_deg)
    limpo = limpar_caminho(req.path_mm, s.epsilon_mm, preserva_deg)
    if len(limpo) < 2:
        return _resultado_degenerado(req.closed, "PATH_DEGENERATE")

    warnings: list[str] = []
    seam_index = None
    seam_strategy = None
    trabalho = limpo

    if req.closed:
        if len(limpo) < 4:
            return _resultado_degenerado(True, "PATH_DEGENERATE")
        trabalho, seam_index, seam_strategy = preparar_fechado(
            limpo, s.closed_path_seam_strategy
        )

    # curvatura
    k_vert = janela_suavizada(
        curvatura_por_vertice(trabalho, closed=req.closed), raio=1
    )
    max_k, avg_k = resumo([k for k in k_vert if k > 0] or [0.0])

    # cantos
    cantos, agudos = detectar_cantos(
        trabalho, s.corner_angle_threshold_deg, s.sharp_corner_threshold_deg, req.closed
    )
    must_hit = posicoes_obrigatorias(trabalho, cantos)
    if agudos:
        warnings.append("SHARP_CORNER")

    # reamostragem
    rs = reamostrar(trabalho, s, k_vert, must_hit, req.closed)
    pts_xy: list[list[float]] = rs["points"]
    if len(pts_xy) < 2:
        return _resultado_degenerado(req.closed, "PATH_DEGENERATE")

    # entrada/saida (paths abertos podem inverter para comecar no melhor extremo)
    if not req.closed and req.entry_strategy != EntryStrategy.START_OF_PATH:
        ref = req.previous_position_mm
        idx = escolher_indice(pts_xy, req.entry_strategy, ref, closed=False)
        # so faz sentido comecar por um dos extremos
        if idx > len(pts_xy) / 2:
            pts_xy = list(reversed(pts_xy))

    if req.reverse:
        pts_xy = list(reversed(pts_xy))

    # single / double / triple
    passe = list(pts_xy)
    if req.run_kind == RunKind.DOUBLE:
        pts_xy = passe + list(reversed(passe))[1:]
    elif req.run_kind == RunKind.TRIPLE:
        pts_xy = passe + list(reversed(passe))[1:] + passe[1:]

    points = [StitchPoint(float(x), float(y)) for x, y in pts_xy]

    # estatisticas + avisos
    stats = estatisticas(points, req.closed)
    warnings += avisos_de_comprimento(stats, s)

    # fidelidade da curva (mede o passe simples contra a geometria limpa)
    passe_pts = [StitchPoint(x, y) for x, y in passe]
    max_dev, mean_dev = desvio_do_caminho(passe_pts, trabalho, req.closed)
    if max_dev > s.max_curve_deviation_mm:
        warnings.append("CURVE_DEVIATION_EXCEEDED")

    # comandos
    commands: list[EmbroideryCommand] = []
    if req.emit_initial_jump:
        commands.append(
            EmbroideryCommand(
                CommandType.JUMP,
                x_mm=points[0].x_mm,
                y_mm=points[0].y_mm,
                thread_color_id=req.thread_color_id,
                object_id=req.object_id,
            )
        )
    for p in points:
        commands.append(
            EmbroideryCommand(
                CommandType.STITCH,
                x_mm=p.x_mm,
                y_mm=p.y_mm,
                thread_color_id=req.thread_color_id,
                object_id=req.object_id,
            )
        )

    L = comprimentos_acumulados(trabalho)[-1]
    entry = [points[0].x_mm, points[0].y_mm]
    exit_ = (
        [points[0].x_mm, points[0].y_mm]
        if req.closed
        else [points[-1].x_mm, points[-1].y_mm]
    )

    return RunningStitchResult(
        points=points,
        commands=commands,
        path_length_mm=L,
        stitch_count=len(points),
        min_actual_length_mm=stats["min"],
        max_actual_length_mm=stats["max"],
        avg_actual_length_mm=stats["avg"],
        p50_length_mm=stats["p50"],
        p95_length_mm=stats["p95"],
        entry_point_mm=entry,
        exit_point_mm=exit_,
        seam_index=seam_index,
        seam_strategy=seam_strategy,
        max_curvature=max_k,
        avg_curvature=avg_k,
        adaptive_points_added=rs["adaptive_points_added"],
        sharp_corner_count=len(agudos),
        max_path_deviation_mm=max_dev,
        mean_path_deviation_mm=mean_dev,
        closed=req.closed,
        warnings=sorted(set(warnings)),
        metadata={
            "corner_count": len(cantos),
            "must_hit_count": len(must_hit),
            "uniform_count": rs["uniform_count"],
            "run_kind": req.run_kind.value,
            "reversed": req.reverse,
        },
    )


# compat Fase 4: assinatura antiga (polyline -> pontos)
def subdividir(polyline, target_length_mm: float, min_length_mm: float = 0.8):
    """Legado (Fase 4). Prefira generate_running."""
    from .types import RunningSettings

    if target_length_mm <= 0:
        raise ValueError("target_length_mm_invalido")
    pts = [[p.x_mm, p.y_mm] for p in polyline]
    fechado = len(pts) >= 3 and _dist(pts[0], pts[-1]) <= 0.05
    req = RunningStitchRequest(
        path_mm=pts,
        closed=fechado,
        settings=RunningSettings(
            target_stitch_length_mm=target_length_mm,
            min_stitch_length_mm=min_length_mm,
            max_stitch_length_mm=max(target_length_mm * 2.0, 4.0),
        ),
        emit_initial_jump=False,
    )
    return generate_running(req).points


def eh_fechada(polyline, tol_mm: float = 0.05) -> bool:
    return (
        len(polyline) >= 3
        and polyline[0].distance_to(polyline[-1]) <= tol_mm
    )
