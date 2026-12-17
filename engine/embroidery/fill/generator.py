"""FillGenerator: Polygon + holes + FillSettings -> sequencia real de STITCH/JUMP."""
from __future__ import annotations

from ..commands import CommandType, EmbroideryCommand
from ..geometry import StitchPoint
from .angle import resolver_angulo
from .estimate import pre_estimar
from .geometry import centro, componentes, rotacionar_geom, rotacionar_ponto
from .routing import gerar_ops
from .types import FillRequest, FillResult
from .validation import estatisticas_stitch, validar_fill

PULA_SE_TEM = {"FILL_STITCH_LIMIT_EXCEEDED", "FILL_REGION_TOO_SMALL", "FILL_TOO_NARROW"}


def _vazio(area: float, angle: float, rs: float, warnings: list[str]) -> FillResult:
    return FillResult(
        commands=[], points=[], row_count=0, stitch_count=0, jump_count=0,
        fill_area_mm2=round(area, 4), path_length_mm=0.0, internal_travel_mm=0.0,
        entry_point_mm=[0.0, 0.0], exit_point_mm=[0.0, 0.0],
        angle_deg=angle, row_spacing_mm=rs,
        min_stitch_length_mm=0.0, avg_stitch_length_mm=0.0, max_stitch_length_mm=0.0,
        rows=[], warnings=sorted(set(warnings)), metadata={"degenerate": True},
    )


def generate_fill(req: FillRequest) -> FillResult:
    s = req.settings
    poly = req.polygon
    if poly.is_empty or poly.area <= 0:
        return _vazio(0.0, s.angle_deg, s.row_spacing_mm, ["FILL_ROW_INVALID"])

    angle_deg, angle_src = resolver_angulo(poly, s)
    warnings: list[str] = []
    all_ops: list[tuple[str, tuple[float, float]]] = []
    row_count = 0
    comps_ok = 0

    for comp in componentes(poly):
        est, w = pre_estimar(comp, s)
        warnings += w
        if PULA_SE_TEM & set(w):
            continue
        origem = centro(comp)
        frame = rotacionar_geom(comp, -angle_deg, origem)
        ops, _rows_dbg, rc = gerar_ops(frame, s, reverse=req.reverse)
        if not ops:
            continue
        comps_ok += 1
        row_count += rc
        # a primeira op de cada componente e um jump (separa ilhas)
        if all_ops and ops and ops[0][0] != "jump":
            all_ops.append(("jump", ops[0][1]))
        for kind, (x, y) in ops:
            rx, ry = rotacionar_ponto(x, y, angle_deg, *origem)
            all_ops.append((kind, (rx, ry)))

    if not all_ops:
        return _vazio(poly.area, angle_deg, s.row_spacing_mm, warnings or ["FILL_ROW_INVALID"])

    # constroi pontos + comandos
    points: list[StitchPoint] = []
    commands: list[EmbroideryCommand] = []
    jump_seg_idx: set[int] = set()  # o segmento points[i]->points[i+1] e um JUMP
    travel_seg_idx: set[int] = set()

    for i, (kind, (x, y)) in enumerate(all_ops):
        points.append(StitchPoint(float(x), float(y)))
        ctype = CommandType.JUMP if kind == "jump" else CommandType.STITCH
        commands.append(
            EmbroideryCommand(
                ctype, x_mm=float(x), y_mm=float(y),
                thread_color_id=req.thread_color_id, object_id=req.object_id,
            )
        )
        if i > 0:
            if kind == "jump":
                jump_seg_idx.add(i - 1)
            elif kind == "travel":
                travel_seg_idx.add(i - 1)

    jump_count = sum(1 for k, _ in all_ops if k == "jump")

    path_len = 0.0
    travel_len = 0.0
    for i in range(len(points) - 1):
        d = points[i].distance_to(points[i + 1])
        if i in jump_seg_idx:
            continue
        if i in travel_seg_idx:
            travel_len += d
        else:
            path_len += d

    stats = estatisticas_stitch(points, jump_seg_idx | travel_seg_idx)
    warnings += validar_fill(points, jump_count, poly, s)

    return FillResult(
        commands=commands,
        points=points,
        row_count=row_count,
        stitch_count=len(points),
        jump_count=jump_count,
        fill_area_mm2=poly.area,
        path_length_mm=path_len,
        internal_travel_mm=travel_len,
        entry_point_mm=[points[0].x_mm, points[0].y_mm],
        exit_point_mm=[points[-1].x_mm, points[-1].y_mm],
        angle_deg=angle_deg,
        row_spacing_mm=s.row_spacing_mm,
        min_stitch_length_mm=stats["min"],
        avg_stitch_length_mm=stats["avg"],
        max_stitch_length_mm=stats["max"],
        rows=[],
        warnings=sorted(set(warnings)),
        metadata={
            "angle_source": angle_src,
            "components": comps_ok,
            "estimated_stitches": None,
            "reversed": req.reverse,
        },
    )
