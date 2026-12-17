"""Orquestrador do underlay. Gera comandos com layer='underlay' ANTES do top stitch."""
from __future__ import annotations

from ..commands import CommandType, EmbroideryCommand
from . import center_walk, edge_walk, fill_underlay, zigzag_underlay
from .running_underlay import comprimento
from .types import UnderlayResult, UnderlaySettings, UnderlayStrategy
from .validation import validar_underlay


def _walk_para_comandos(pts, object_id, thread_color_id) -> list[EmbroideryCommand]:
    cmds = [
        EmbroideryCommand(CommandType.JUMP, x_mm=pts[0][0], y_mm=pts[0][1],
                          thread_color_id=thread_color_id, object_id=object_id, layer="underlay")
    ]
    for x, y in pts:
        cmds.append(
            EmbroideryCommand(CommandType.STITCH, x_mm=x, y_mm=y,
                              thread_color_id=thread_color_id, object_id=object_id, layer="underlay")
        )
    return cmds


def generate_underlay(
    *,
    kind: str,                       # 'satin' | 'fill' | 'running'
    geom,
    settings: UnderlaySettings,
    centerline_mm: list[list[float]] | None = None,
    satin_width_mm: float = 0.0,
    top_fill_angle_deg: float = 0.0,
    object_id: int | None = None,
    thread_color_id: int | None = None,
) -> UnderlayResult:
    estrategias = [
        s for s in (settings.strategies or [])
        if s not in ("none", UnderlayStrategy.NONE.value)
    ]
    if not estrategias:
        return UnderlayResult(commands=[], stitch_count=0, path_length_mm=0.0, layers=[])

    commands: list[EmbroideryCommand] = []
    warnings: list[str] = []
    layers: list[str] = []
    todos_pts: list[list[float]] = []
    path_len = 0.0

    for est in estrategias:
        if est == UnderlayStrategy.CENTER_WALK.value:
            if not centerline_mm:
                warnings.append("UNDERLAY_INVALID")
                continue
            pts, w = center_walk.build(centerline_mm, settings)
            warnings += w
            if len(pts) >= 2:
                commands += _walk_para_comandos(pts, object_id, thread_color_id)
                todos_pts += pts
                path_len += comprimento(pts)
                layers.append(est)

        elif est == UnderlayStrategy.EDGE_WALK.value:
            caminhos, w = edge_walk.build(geom, settings)
            warnings += w
            for pts in caminhos:
                commands += _walk_para_comandos(pts, object_id, thread_color_id)
                todos_pts += pts
                path_len += comprimento(pts)
            if caminhos:
                layers.append(est)

        elif est == UnderlayStrategy.ZIGZAG.value:
            if not centerline_mm:
                warnings.append("UNDERLAY_INVALID")
                continue
            pts, w = zigzag_underlay.build(centerline_mm, satin_width_mm, settings)
            warnings += w
            if len(pts) >= 2:
                commands += _walk_para_comandos(pts, object_id, thread_color_id)
                todos_pts += pts
                path_len += comprimento(pts)
                layers.append(est)

        elif est == UnderlayStrategy.LIGHT_FILL.value:
            cmds, w, plen = fill_underlay.build(
                geom, top_fill_angle_deg, settings, object_id, thread_color_id
            )
            warnings += w
            for c in cmds:
                c.layer = "underlay"
                if c.type in (CommandType.STITCH, CommandType.JUMP) and c.x_mm is not None:
                    todos_pts.append([c.x_mm, c.y_mm])
            if cmds:
                commands += cmds
                path_len += plen
                layers.append(est)

    if todos_pts:
        warnings += validar_underlay(todos_pts, geom, settings)

    return UnderlayResult(
        commands=commands,
        stitch_count=sum(1 for c in commands if c.type == CommandType.STITCH),
        path_length_mm=path_len,
        layers=layers,
        warnings=sorted(set(warnings)),
        metadata={"kind": kind, "strategies_requested": estrategias},
    )
