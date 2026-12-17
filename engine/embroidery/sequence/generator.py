"""Sequenciador global (Fase 9): varios objetos planejados -> UMA sequencia de comandos.

NAO recalcula running/fill/satin/underlay. Recebe os segmentos ja gerados por objeto
(STITCH/JUMP, na ordem, com `layer`) e apenas: escolhe ordem, considera reverse quando
seguro, conecta objetos (SAFE travel / JUMP / TRIM) e insere COLOR_CHANGE + END.
"""
from __future__ import annotations

import math

from ..commands import CommandType, EmbroideryCommand
from .cleanup import limpar_redundantes
from .color_groups import agrupar_por_cor
from .constraints import (
    construir_constraints,
    detectar_ciclo,
    ordenar_topologicamente,
    respeita_constraints,
)
from .metrics import custo_sequencia, estimar_tempo_segundos, ganho_pct
from .route import duas_opt, nearest_neighbor
from .travel import JUMP, JUMP_TRIM, SAFE, classificar, travel_stitch_points
from .types import GlobalSequenceResult, SequenceSettings

_RUNNING = ("running_centerline", "running_outline", "running_candidate")


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _seg_pontos(cmds):
    return [(c.x_mm, c.y_mm) for c in cmds if c.type == CommandType.STITCH]


def _pode_reverter(o, cmds) -> bool:
    if o.strategy not in _RUNNING:
        return False
    if any(getattr(c, "layer", "top") == "underlay" for c in cmds):
        return False
    return len(_seg_pontos(cmds)) >= 2


def _entry_exit(o, cmds):
    ss = o.stitch_summary or {}
    pts = _seg_pontos(cmds)
    entry = ss.get("entry_point_mm") or (list(pts[0]) if pts else [0.0, 0.0])
    exit_ = ss.get("exit_point_mm") or (list(pts[-1]) if pts else entry)
    return [float(entry[0]), float(entry[1])], [float(exit_[0]), float(exit_[1])]


def _emitir_segmento(cmds, direction):
    """Devolve lista de STITCH (sem JUMP inicial) na direcao pedida, preservando layer."""
    stitches = [c for c in cmds if c.type == CommandType.STITCH]
    if direction == "REVERSE":
        stitches = list(reversed(stitches))
    out = []
    for c in stitches:
        out.append(EmbroideryCommand(
            CommandType.STITCH, x_mm=c.x_mm, y_mm=c.y_mm,
            thread_color_id=c.thread_color_id, object_id=c.object_id,
            layer=getattr(c, "layer", "top"),
        ))
    return out


def _custo_de_ordem(ordem, direcoes, info, geoms, settings):
    """Simula a ordem e devolve (travel_mm, jumps, trims, color_changes)."""
    pos = None
    cor = None
    travel = jumps = trims = ccs = 0.0
    for oid in ordem:
        d = direcoes.get(oid, "FORWARD")
        ent = info[oid]["exit"] if d == "REVERSE" else info[oid]["entry"]
        sai = info[oid]["entry"] if d == "REVERSE" else info[oid]["exit"]
        if info[oid]["cor"] != cor:
            ccs += 1
            cor = info[oid]["cor"]
            pos = None
        if pos is not None:
            kind, dd = classificar(pos, ent, geoms, oid, settings)
            travel += dd
            if kind == JUMP:
                jumps += 1
            elif kind == JUMP_TRIM:
                jumps += 1
                trims += 1
        pos = sai
    return travel, int(jumps), int(trims), int(ccs)


def sequenciar(objetos, segmentos, settings: SequenceSettings | None = None) -> GlobalSequenceResult:
    settings = settings or SequenceSettings()
    warnings: list[str] = []

    planned = [o for o in objetos if o.status == "PLANNED" and segmentos.get(o.id)]
    faltando = [o for o in objetos if o.status == "PLANNED" and not segmentos.get(o.id)]
    if faltando:
        warnings.append("SEQUENCE_OBJECT_NOT_PLANNED")
    if any(o.status in ("PENDING", "ERROR") for o in objetos if o.strategy != "skip"):
        warnings.append("SEQUENCE_OBJECT_NOT_PLANNED")

    if not planned:
        cmds = [EmbroideryCommand(CommandType.END)]
        return GlobalSequenceResult(object_order=[], commands=cmds, warnings=warnings)

    ids = [o.id for o in planned]
    por_id = {o.id: o for o in planned}
    geoms = {o.id: o.geometry for o in planned}
    info: dict[int, dict] = {}
    for o in planned:
        seg = segmentos[o.id]
        ent, sai = _entry_exit(o, seg)
        if not (all(map(math.isfinite, ent)) and all(map(math.isfinite, sai))):
            warnings.append("SEQUENCE_ENTRY_EXIT_MISSING")
        info[o.id] = {
            "entry": ent, "exit": sai, "cor": o.thread_color_id,
            "can_reverse": _pode_reverter(o, seg), "order_hint": o.order_hint,
        }

    def desempate(oid: int):
        return (por_id[oid].order_hint, oid)

    cons, w = construir_constraints(planned, settings)
    warnings += w

    ciclo = detectar_ciclo(ids, cons)
    if ciclo:
        warnings.append("SEQUENCE_DEPENDENCY_CYCLE")
        cons = []  # nao da pra respeitar — segue so por desempate estavel

    # ---- ordem NAIVE (ordem de entrada / order_hint) ----------------------
    naive_ordem = sorted(ids, key=desempate)
    naive_dir = {i: "FORWARD" for i in ids}
    n_travel, n_j, n_t, n_cc = _custo_de_ordem(naive_ordem, naive_dir, info, geoms, settings)
    naive_cost = custo_sequencia(
        travel_distance_mm=n_travel, jump_count=n_j, trim_count=n_t,
        color_change_count=n_cc, settings=settings,
    )

    # ---- ordem OTIMIZADA --------------------------------------------------
    topo = ordenar_topologicamente(ids, cons, desempate)
    grupos = agrupar_por_cor(topo, {i: info[i]["cor"] for i in ids}, cons, settings)

    opt_ordem: list[int] = []
    opt_dir: dict[int, str] = {}
    pos = None
    for g in grupos:
        rota_info = {
            oid: {
                "entry": info[oid]["entry"], "exit": info[oid]["exit"],
                "can_reverse": info[oid]["can_reverse"], "order_hint": info[oid]["order_hint"],
            }
            for oid in g.object_ids
        }
        ordem_g, dir_g = nearest_neighbor(g.object_ids, rota_info, cons, pos, desempate)
        if settings.optimize_distance:
            ordem_g, dir_g = duas_opt(ordem_g, dir_g, rota_info, cons, pos)
        for oid in ordem_g:
            opt_ordem.append(oid)
            opt_dir[oid] = dir_g.get(oid, "FORWARD")
            d = opt_dir[oid]
            pos = info[oid]["entry"] if d == "REVERSE" else info[oid]["exit"]

    if not respeita_constraints(opt_ordem, cons):
        warnings.append("SEQUENCE_NO_VALID_ORDER")
        opt_ordem, opt_dir = naive_ordem, naive_dir

    o_travel, o_j, o_t, o_cc = _custo_de_ordem(opt_ordem, opt_dir, info, geoms, settings)
    opt_cost = custo_sequencia(
        travel_distance_mm=o_travel, jump_count=o_j, trim_count=o_t,
        color_change_count=o_cc, settings=settings,
    )

    # spec 38: nunca piorar — mas so cai para a naive se ela tambem respeitar as constraints
    naive_valida = respeita_constraints(naive_ordem, cons)
    if opt_cost > naive_cost + 1e-6 and naive_valida:
        warnings.append("SEQUENCE_OPTIMIZATION_NO_GAIN")
        ordem, direcoes = naive_ordem, naive_dir
        usado_cost, usado = naive_cost, (n_travel, n_j, n_t, n_cc)
    else:
        ordem, direcoes = opt_ordem, opt_dir
        usado_cost, usado = opt_cost, (o_travel, o_j, o_t, o_cc)

    # ---- montagem dos global_commands ----------------------------------
    cmds: list[EmbroideryCommand] = []
    transitions: list[dict] = []
    pos = None
    cor_atual: int | None = None
    travel_mm = jump_mm = stitched_travel_mm = 0.0
    jump_count = trim_count = color_changes = 0

    for oid in ordem:
        o = por_id[oid]
        seg = segmentos[oid]
        d = direcoes.get(oid, "FORWARD")
        ent = info[oid]["exit"] if d == "REVERSE" else info[oid]["entry"]
        sai = info[oid]["entry"] if d == "REVERSE" else info[oid]["exit"]

        troca_cor = o.thread_color_id != cor_atual
        if troca_cor:
            if pos is not None and _dist(pos, ent) >= settings.trim_threshold_mm:
                cmds.append(EmbroideryCommand(CommandType.TRIM))
                trim_count += 1
            if cor_atual is not None:
                cmds.append(EmbroideryCommand(
                    CommandType.COLOR_CHANGE, thread_color_id=o.thread_color_id))
                color_changes += 1
            cor_atual = o.thread_color_id
            pos_para_travel = None if cor_atual is not None and pos is None else pos
        # travel entre objetos (mesma cor) ou apos color change
        kind = None
        if pos is not None and not troca_cor:
            kind, dd = classificar(pos, ent, geoms, oid, settings)
            travel_mm += dd
            if kind == SAFE:
                for p in travel_stitch_points(pos, ent, settings):
                    cmds.append(EmbroideryCommand(
                        CommandType.STITCH, x_mm=p[0], y_mm=p[1],
                        thread_color_id=o.thread_color_id, object_id=oid, layer="top"))
                    stitched_travel_mm += 0.0
                stitched_travel_mm += dd
            elif kind == JUMP_TRIM:
                cmds.append(EmbroideryCommand(CommandType.TRIM))
                trim_count += 1
                cmds.append(EmbroideryCommand(
                    CommandType.JUMP, x_mm=ent[0], y_mm=ent[1],
                    thread_color_id=o.thread_color_id, object_id=oid))
                jump_count += 1
                jump_mm += dd
            else:  # JUMP
                cmds.append(EmbroideryCommand(
                    CommandType.JUMP, x_mm=ent[0], y_mm=ent[1],
                    thread_color_id=o.thread_color_id, object_id=oid))
                jump_count += 1
                jump_mm += dd
        else:
            # primeiro objeto (da cor) — JUMP de posicionamento sem trim
            cmds.append(EmbroideryCommand(
                CommandType.JUMP, x_mm=ent[0], y_mm=ent[1],
                thread_color_id=o.thread_color_id, object_id=oid))
            jump_count += 1
            if pos is not None:
                d0 = _dist(pos, ent)
                travel_mm += d0
                jump_mm += d0

        transitions.append({
            "to": oid, "kind": kind or "JUMP",
            "dist_mm": round(_dist(pos, ent), 2) if pos is not None else 0.0,
            "direction": d,
        })

        cmds.extend(_emitir_segmento(seg, d))
        pos = sai

    cmds.append(EmbroideryCommand(CommandType.END))
    cmds, limpeza_w = limpar_redundantes(cmds)
    warnings += limpeza_w

    stitch_total = sum(1 for c in cmds if c.type == CommandType.STITCH)
    top_total = sum(1 for c in cmds if c.type == CommandType.STITCH and getattr(c, "layer", "top") == "top")
    under_total = stitch_total - top_total

    if jump_count > max(12, 3 * len(ordem)):
        warnings.append("SEQUENCE_EXCESSIVE_JUMPS")
    if trim_count > max(6, len(ordem)):
        warnings.append("SEQUENCE_EXCESSIVE_TRIMS")
    if color_changes > max(4, len({info[i]["cor"] for i in ids}) + 2):
        warnings.append("SEQUENCE_EXCESSIVE_COLOR_CHANGES")

    tempo = estimar_tempo_segundos(
        stitch_count=stitch_total, jump_count=jump_count, trim_count=trim_count,
        color_change_count=color_changes, settings=settings,
    )

    res = GlobalSequenceResult(
        object_order=list(ordem),
        commands=cmds,
        total_stitch_count=stitch_total,
        total_jump_count=jump_count,
        total_trim_count=trim_count,
        total_color_changes=color_changes,
        travel_distance_mm=travel_mm,
        jump_distance_mm=jump_mm,
        stitched_travel_distance_mm=stitched_travel_mm,
        total_path_length_mm=travel_mm,
        estimated_sequence_cost=usado_cost,
        naive_cost=naive_cost,
        optimized_cost=opt_cost,
        optimization_gain_pct=ganho_pct(naive_cost, usado_cost),
        estimated_machine_time_seconds=tempo,
        final_position_mm=[round(pos[0], 3), round(pos[1], 3)] if pos else None,
        directions={i: direcoes.get(i, "FORWARD") for i in ordem},
        transitions=transitions,
        warnings=warnings,
        metadata={
            "group_count": len(grupos),
            "cycle_detected": ciclo,
            "underlay_stitch_count": under_total,
            "top_stitch_count": top_total,
            "naive_breakdown": {"travel_mm": round(n_travel, 2), "jumps": n_j,
                                "trims": n_t, "color_changes": n_cc},
            "optimized_breakdown": {"travel_mm": round(usado[0], 2), "jumps": usado[1],
                                    "trims": usado[2], "color_changes": usado[3]},
            "weights": {"distance": settings.distance_cost, "jump": settings.jump_cost,
                        "trim": settings.trim_cost, "color_change": settings.color_change_cost},
            "estimate_status": "UNVERIFIED_ESTIMATE",
        },
    )
    return res
