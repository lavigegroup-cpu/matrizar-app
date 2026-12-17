"""Orquestrador: ProcessedArtwork + parametros fisicos -> EmbroideryPattern.

Nao recebe caminho/URL. Nao acessa disco/rede. Deterministico.
"""
from __future__ import annotations

import hashlib
import json
import time

from shapely.geometry import MultiPolygon, Polygon

from .checksum import pattern_checksum
from .classify import GeoClass, ROLE_POR_CLASSE, STRATEGY_POR_CLASSE, analisar_regiao
from .commands import CommandType, EmbroideryCommand
from .geometry import StitchPoint, construir_poligono
from .hoop import validar_bastidor
from .objects import EmbroideryObject
from .palette import construir_paleta
from .pattern import EmbroideryPattern
from .plan import EmbroideryPlan, PlanItem
from .fill import FillRequest, generate_fill
from .fill.geometry import principal_axis_angle
from .satin import SatinRequest, generate_satin
from .presets import PresetResolver
from .compensation import compensar, validar_compensacao
from .underlay import generate_underlay
from .sequence import SequenceSettings, sequenciar, validar_sequencia_global
from .simulation import MachineTimingProfile, simular_pattern, timeline_compacta
from .preview_tech import preview_tecnico
from .running import EntryStrategy, RunningStitchRequest, generate_running
from .running.geometry import _dist as _dist_xy
from .units import CoordinateTransform
from .size_model import SizeModel
from .fidelity import compute_shape_fidelity
from .validator import validar_pattern
from .version import (
    EMBROIDERY_ENGINE_VERSION,
    SIMULATION_RENDERER_VERSION,
    TIMING_PROFILE_VERSION,
)
from .warnings import WarningCode


def _cor_para_id(paleta_hex: list[str], cor_hex: str) -> int:
    cor_hex = (cor_hex or "").lower()
    if cor_hex in paleta_hex:
        return paleta_hex.index(cor_hex)
    return 0  # fallback: primeira cor


def _params_objeto(rp: dict) -> dict:
    return {
        k: rp[k]
        for k in (
            "running_target_length_mm",
            "running_min_length_mm",
            "min_feature_mm",
            "max_stitch_length_mm",
            "min_stitch_length_mm",
            "density_mm",
            "underlay",
            "pull_compensation_mm",
        )
        if k in rp
    }


def _artwork_bbox_px(processed_artwork: dict) -> tuple[float, float, float, float] | None:
    """Bounding box da arte visivel em pixels do canvas: (x0, y0, w, h).

    Preferir isto ao canvas para o sizing: uma PNG com muito espaco vazio nao deve
    ditar a proporcao do bordado. O `(x0, y0)` e essencial: sem subtrair essa
    origem, a arte fica deslocada (empurrada pra fora do bastidor) porque a escala
    e calculada a partir da largura da bbox, nao do canvas.
    """
    xs0: list[float] = []
    ys0: list[float] = []
    xs1: list[float] = []
    ys1: list[float] = []
    for reg in processed_artwork.get("regions", []):
        bb = reg.get("bounding_box") or reg.get("bbox")
        if bb and len(bb) == 4:
            x, y, w, h = (float(v) for v in bb)
            xs0.append(x); ys0.append(y); xs1.append(x + w); ys1.append(y + h)
            continue
        poly = reg.get("polygon") or []
        if len(poly) >= 3:
            px = [float(p[0]) for p in poly]
            py = [float(p[1]) for p in poly]
            xs0.append(min(px)); ys0.append(min(py))
            xs1.append(max(px)); ys1.append(max(py))
    if not xs0:
        return None
    x0, y0 = min(xs0), min(ys0)
    w = max(xs1) - x0
    h = max(ys1) - y0
    if w <= 0 or h <= 0:
        return None
    return (x0, y0, w, h)


def build_pattern(
    processed_artwork: dict,
    width_mm: float | None = None,
    height_mm: float | None = None,
    *,
    preserve_aspect_ratio: bool = True,
    fabric: str | None = None,
    art_type: str | None = None,
    style: str | None = None,
    fabric_preset: dict | None = None,
    digitizing_preset: dict | None = None,
    preset_version: int | None = None,
    processed_checksum: str | None = None,
    image_engine_version: str = "image-v1",
    hoop_mm: tuple[float, float] | None = None,
) -> dict:
    t0 = time.perf_counter()

    pw = int(processed_artwork.get("width_px") or processed_artwork.get("width") or 0)
    ph = int(processed_artwork.get("height_px") or processed_artwork.get("height") or 0)
    if pw <= 0 or ph <= 0:
        raise ValueError("dimensoes_invalidas")
    # dimensao informada explicitamente e invalida -> erro
    if width_mm is not None and width_mm <= 0:
        raise ValueError("dimensoes_invalidas")
    if height_mm is not None and height_mm <= 0:
        raise ValueError("dimensoes_invalidas")
    if width_mm is None and height_mm is None:
        raise ValueError("dimensoes_invalidas")

    # --- tamanho: modelo explicito, proporcao preservada por padrao ---
    bbox_full = _artwork_bbox_px(processed_artwork)
    bbox_wh = (bbox_full[2], bbox_full[3]) if bbox_full else None
    size_model = SizeModel.resolve(
        canvas_px=(pw, ph),
        requested_width_mm=float(width_mm) if width_mm and width_mm > 0 else None,
        requested_height_mm=(
            float(height_mm) if height_mm and height_mm > 0 else None
        ),
        preserve_aspect_ratio=bool(preserve_aspect_ratio),
        artwork_bbox_px=bbox_wh,
    )
    # Quando o sizing usa a bbox da arte, as coordenadas de pixel precisam ser
    # transladadas para a origem da bbox: a escala (mm/px) foi derivada da LARGURA
    # da bbox, entao um pixel em x do canvas viraria x*escala mm e a arte sairia
    # deslocada pra fora do bastidor. Subtraindo (ox, oy) a arte ocupa [0, eff_mm].
    if bbox_full and size_model.aspect_ratio_source == "artwork_bbox":
        px_ox, px_oy = bbox_full[0], bbox_full[1]
    else:
        px_ox, px_oy = 0.0, 0.0
    ct = CoordinateTransform(
        pw,
        ph,
        pw * size_model.scale_x_mm_per_px,
        ph * size_model.scale_y_mm_per_px,
    )

    resolver = PresetResolver(fabric_preset, digitizing_preset, preset_version)
    rp = resolver.resolve(fabric, art_type, style).to_dict()

    paleta_hex = [h.lower() for h in processed_artwork.get("palette", [])]
    paleta = construir_paleta(paleta_hex)

    objetos: list[EmbroideryObject] = []
    warnings_globais: list[str] = []
    oid = 0

    for reg in processed_artwork.get("regions", []):
        ext_px = reg.get("polygon") or []
        holes_px = reg.get("holes") or []
        if len(ext_px) < 4:
            warnings_globais.append(WarningCode.GEOMETRY_INVALID.value)
            continue

        ext_mm = ct.polygon_to_mm(
            [[float(x) - px_ox, float(y) - px_oy] for x, y in ext_px]
        )
        holes_mm = [
            ct.polygon_to_mm([[float(x) - px_ox, float(y) - px_oy] for x, y in h])
            for h in holes_px
        ]

        gr = construir_poligono(ext_mm, holes_mm)
        obj_warnings: list[str] = []
        if not gr.valida or gr.poligono is None:
            warnings_globais.append(WarningCode.GEOMETRY_INVALID.value)
            continue
        if gr.reparada:
            obj_warnings.append(WarningCode.GEOMETRY_REPAIRED.value)

        geom: Polygon | MultiPolygon = gr.poligono
        analysis = analisar_regiao(geom, rp)
        classe = GeoClass(analysis["classification"])
        role = ROLE_POR_CLASSE[classe]
        strategy = STRATEGY_POR_CLASSE[classe]

        if classe == GeoClass.TOO_SMALL:
            obj_warnings.append(WarningCode.FEATURE_TOO_SMALL.value)
        if classe == GeoClass.TOO_COMPLEX:
            obj_warnings.append(WarningCode.REGION_TOO_COMPLEX.value)
        if classe in (GeoClass.NARROW_REGION, GeoClass.FILLED_REGION):
            obj_warnings.append(WarningCode.PLANNING_PENDING.value)
        if classe == GeoClass.NARROW_REGION and not analysis.get("centerline_mm"):
            obj_warnings.append(WarningCode.CENTERLINE_UNAVAILABLE.value)
        if classe == GeoClass.LINE_CANDIDATE and analysis.get("centerline_branched"):
            obj_warnings.append("BRANCHED_CENTERLINE")
        if analysis["hole_count"] and any(
            _area_anel(h) < rp["min_feature_mm"] ** 2 for h in _interiores(geom)
        ):
            obj_warnings.append(WarningCode.HOLE_TOO_SMALL.value)

        hint = reg.get("running_hint")
        if hint:
            analysis["running_hint"] = hint

        oid += 1
        cor_id = _cor_para_id(paleta_hex, reg.get("color", ""))
        minx, miny, maxx, maxy = geom.bounds
        objetos.append(
            EmbroideryObject(
                id=oid,
                source_region_id=int(reg.get("id", oid)),
                thread_color_id=cor_id,
                color_hex=(reg.get("color") or (paleta_hex[cor_id] if paleta_hex else "#000000")),
                role=role,
                strategy=strategy,
                order_hint=0,
                bbox_mm=[minx, miny, maxx - minx, maxy - miny],
                geometry=geom,
                analysis=analysis,
                parameters=_params_objeto(rp),
                warnings=obj_warnings,
                status="SKIPPED" if classe == GeoClass.TOO_SMALL else "PENDING",
            )
        )

    # ordem preliminar: agrupa por cor, maiores primeiro
    objetos.sort(key=lambda o: (o.thread_color_id, -o.analysis.get("area_mm2", 0.0)))
    for i, o in enumerate(objetos):
        o.order_hint = i

    # ---- comandos: running (Fase 5) + fill/tatami (Fase 6) ----------------
    _rp_obj = PresetResolver(
        fabric_preset, digitizing_preset, preset_version
    ).resolve(fabric, art_type, style)
    running_settings = _rp_obj.to_running_settings()
    fill_settings = _rp_obj.to_fill_settings()
    satin_settings = _rp_obj.to_satin_settings()

    commands: list[EmbroideryCommand] = []
    plan_items: list[PlanItem] = []
    running_total = 0
    running_object_count = 0
    running_path_len = 0.0
    todos_segmentos: list[float] = []
    sharp_total = 0
    adaptive_total = 0
    closed_total = 0
    fill_object_count = 0
    fill_row_total = 0
    fill_stitch_total = 0
    fill_jump_total = 0
    fill_area_total = 0.0
    fill_path_total = 0.0
    fill_travel_total = 0.0
    fill_angles: set[float] = set()
    satin_object_count = 0
    satin_stitch_total = 0
    satin_pair_total = 0
    satin_path_total = 0.0
    satin_split_total = 0
    satin_widths: list[float] = []
    underlay_stitch_total = 0
    underlay_path_total = 0.0
    compensated_object_count = 0
    cor_atual: int | None = None
    algum_ponto_antes = False

    def _preparar(o, kind: str, geom_in):
        """Fase 8: compensacao + underlay ANTES do top stitch.

        Retorna (geom_top, underlay_result, compensation_result).
        """
        comp = compensar(geom_in, kind, _rp_obj.to_compensation_settings(kind))
        o.warnings = sorted(set(o.warnings + comp.warnings + validar_compensacao(comp, _rp_obj.to_compensation_settings(kind))))
        geom_top = comp.compensated_geometry if kind != "running" else geom_in
        # nunca deixar a compensacao invadir os buracos originais
        if kind != "running" and comp.changed:
            for _h in _interiores(geom_in):
                try:
                    geom_top = geom_top.difference(Polygon(_h))
                except Exception:  # noqa: BLE001
                    pass
            if geom_top.geom_type not in ("Polygon", "MultiPolygon") or geom_top.is_empty:
                geom_top = comp.compensated_geometry
        cl = o.analysis.get("centerline_mm")
        centerline = [list(p) for p in cl] if cl else None
        wp = o.analysis.get("width_profile") or []
        _vals = []
        for w in wp:
            if isinstance(w, (int, float)):
                _vals.append(float(w))
            elif isinstance(w, (list, tuple)) and len(w) >= 2:
                _vals.append(float(w[1]))
        sat_w = (sum(_vals) / len(_vals)) if _vals else float(
            o.analysis.get("width_avg_mm") or 0.0
        )
        und = generate_underlay(
            kind=kind,
            geom=geom_top,
            settings=_rp_obj.to_underlay_settings(kind),
            centerline_mm=centerline,
            satin_width_mm=sat_w,
            top_fill_angle_deg=float(fill_settings.angle_deg),
            object_id=o.id,
            thread_color_id=o.thread_color_id,
        )
        o.warnings = sorted(set(o.warnings + und.warnings))
        return geom_top, und, comp

    _fab = _rp_obj.fabric

    def _somar_fase8(o, und, comp, top_count: int):
        o.stitch_summary["underlay_strategy"] = list(und.layers)
        o.stitch_summary["underlay_stitch_count"] = und.stitch_count
        o.stitch_summary["underlay_path_length_mm"] = round(und.path_length_mm, 3)
        o.stitch_summary["top_stitch_count"] = top_count
        o.stitch_summary["total_stitch_count"] = top_count + und.stitch_count
        o.stitch_summary["pull_compensation_mm"] = round(comp.compensation_mm, 3)
        o.stitch_summary["fabric_preset"] = _fab.fabric_type if _fab else None
        o.stitch_summary["fabric_preset_version"] = _fab.preset_version if _fab else None

    def _emitir_tatami(o) -> bool:
        """Gera tatami_fill para o objeto. Retorna True se planejou. Usado pela
        classe FILLED/TOO_COMPLEX e como fallback quando o satin nao pode ser gerado."""
        nonlocal cor_atual, algum_ponto_antes, compensated_object_count
        nonlocal underlay_stitch_total, underlay_path_total
        nonlocal fill_object_count, fill_row_total, fill_stitch_total, fill_jump_total
        nonlocal fill_area_total, fill_path_total, fill_travel_total
        _gt, _und, _comp = _preparar(o, "fill", o.geometry)
        fres = generate_fill(
            FillRequest(
                polygon=_gt,
                settings=fill_settings,
                object_id=o.id,
                thread_color_id=o.thread_color_id,
            )
        )
        bloqueio = {
            "FILL_STITCH_LIMIT_EXCEEDED",
            "FILL_REGION_TOO_SMALL",
            "FILL_TOO_NARROW",
            "FILL_ROW_INVALID",
        }
        if fres.stitch_count >= 2 and not (bloqueio & set(fres.warnings)):
            if o.thread_color_id != cor_atual:
                commands.append(
                    EmbroideryCommand(
                        CommandType.COLOR_CHANGE, thread_color_id=o.thread_color_id
                    )
                )
                cor_atual = o.thread_color_id
            elif algum_ponto_antes:
                commands.append(EmbroideryCommand(CommandType.TRIM))
            commands.extend(_und.commands)
            underlay_stitch_total += _und.stitch_count
            underlay_path_total += _und.path_length_mm
            if _comp.changed:
                compensated_object_count += 1
            for _c in fres.commands:
                _c.layer = "top"
            commands.extend(fres.commands)
            o.status = "PLANNED"
            o.strategy = "tatami_fill"
            for _w in ("PLANNING_PENDING", "CENTERLINE_UNAVAILABLE"):
                if _w in o.warnings:
                    o.warnings.remove(_w)
            o.warnings = sorted(set(o.warnings + fres.warnings))
            o.stitch_summary = {
                "strategy": "tatami_fill",
                "row_count": fres.row_count,
                "stitch_count": fres.stitch_count,
                "jump_count": fres.jump_count,
                "fill_area_mm2": round(fres.fill_area_mm2, 3),
                "row_spacing_mm": round(fres.row_spacing_mm, 4),
                "angle_deg": fres.angle_deg,
                "path_length_mm": round(fres.path_length_mm, 3),
                "internal_travel_mm": round(fres.internal_travel_mm, 3),
                "entry_point_mm": fres.entry_point_mm,
                "exit_point_mm": fres.exit_point_mm,
                "min_mm": round(fres.min_stitch_length_mm, 3),
                "avg_mm": round(fres.avg_stitch_length_mm, 3),
                "max_mm": round(fres.max_stitch_length_mm, 3),
            }
            _somar_fase8(o, _und, _comp, fres.stitch_count)
            fill_object_count += 1
            fill_row_total += fres.row_count
            fill_stitch_total += fres.stitch_count
            fill_jump_total += fres.jump_count
            fill_area_total += fres.fill_area_mm2
            fill_path_total += fres.path_length_mm
            fill_travel_total += fres.internal_travel_mm
            fill_angles.add(round(fres.angle_deg, 1))
            algum_ponto_antes = True
            return True
        o.warnings = sorted(set(o.warnings + fres.warnings))
        return False

    for o in objetos:
        classe = o.analysis.get("classification")
        hint = o.analysis.get("running_hint")
        # eixo dominante (PCA) — salvo sempre, ainda nao aplicado automaticamente
        if "principal_axis_angle" not in o.analysis:
            try:
                o.analysis["principal_axis_angle"] = principal_axis_angle(o.geometry)
            except Exception:  # noqa: BLE001
                o.analysis["principal_axis_angle"] = 0.0

        caminho: list[list[float]] | None = None
        fechado = False
        estrategia = None
        if classe == "LINE_CANDIDATE" and o.analysis.get("centerline_mm"):
            caminho = [list(p) for p in o.analysis["centerline_mm"]]
            fechado = len(caminho) >= 4 and _dist_xy(caminho[0], caminho[-1]) <= max(
                3.0, running_settings.target_stitch_length_mm * 1.5
            )
            estrategia = "running_centerline"
        elif hint == "outline":
            g = o.geometry if o.geometry.geom_type == "Polygon" else max(
                o.geometry.geoms, key=lambda p: p.area
            )
            caminho = [list(c) for c in g.exterior.coords]
            fechado = True
            estrategia = "running_outline"

        if caminho and len(caminho) >= 2:
            req = RunningStitchRequest(
                path_mm=caminho,
                closed=fechado,
                settings=running_settings,
                entry_strategy=EntryStrategy.START_OF_PATH,
                exit_strategy=EntryStrategy.START_OF_PATH,
                object_id=o.id,
                thread_color_id=o.thread_color_id,
                emit_initial_jump=True,
            )
            try:
                res = generate_running(req)
            except ValueError:
                res = None

            if res and res.stitch_count >= 2:
                if o.thread_color_id != cor_atual:
                    commands.append(
                        EmbroideryCommand(
                            CommandType.COLOR_CHANGE, thread_color_id=o.thread_color_id
                        )
                    )
                    cor_atual = o.thread_color_id
                elif algum_ponto_antes:
                    commands.append(EmbroideryCommand(CommandType.TRIM))

                _gt, _und, _comp = _preparar(o, "running", o.geometry)
                commands.extend(_und.commands)
                underlay_stitch_total += _und.stitch_count
                underlay_path_total += _und.path_length_mm
                if _comp.changed:
                    compensated_object_count += 1
                for _c in res.commands:
                    _c.layer = "top"
                commands.extend(res.commands)

                o.status = "PLANNED"
                o.strategy = estrategia
                o.warnings = sorted(set(o.warnings + res.warnings))
                o.stitch_summary = {
                    "path_length_mm": round(res.path_length_mm, 3),
                    "stitch_count": res.stitch_count,
                    "min_mm": round(res.min_actual_length_mm, 3),
                    "avg_mm": round(res.avg_actual_length_mm, 3),
                    "max_mm": round(res.max_actual_length_mm, 3),
                    "p50_mm": round(res.p50_length_mm, 3),
                    "p95_mm": round(res.p95_length_mm, 3),
                    "closed": res.closed,
                    "entry_point_mm": res.entry_point_mm,
                    "exit_point_mm": res.exit_point_mm,
                    "seam_index": res.seam_index,
                    "seam_strategy": res.seam_strategy,
                    "adaptive_points_added": res.adaptive_points_added,
                    "sharp_corner_count": res.sharp_corner_count,
                    "max_path_deviation_mm": round(res.max_path_deviation_mm, 4),
                }
                _somar_fase8(o, _und, _comp, res.stitch_count)
                running_total += res.stitch_count
                running_object_count += 1
                running_path_len += res.path_length_mm
                sharp_total += res.sharp_corner_count
                adaptive_total += res.adaptive_points_added
                closed_total += 1 if res.closed else 0
                for i in range(res.stitch_count - 1):
                    todos_segmentos.append(
                        res.points[i].distance_to(res.points[i + 1])
                    )
                algum_ponto_antes = True
                if "PLANNING_PENDING" in o.warnings:
                    o.warnings.remove("PLANNING_PENDING")

        # ---- FILL / TATAMI para regioes preenchidas (Fase 6) --------------
        elif classe in ("FILLED_REGION", "TOO_COMPLEX"):
            _emitir_tatami(o)

        # ---- SATIN para regioes estreitas (Fase 7) ------------------------
        elif classe == "NARROW_REGION":
            cl = o.analysis.get("centerline_mm")
            if not cl:
                o.warnings = sorted(set(o.warnings + ["SATIN_CENTERLINE_INVALID"]))
                # sem centerline coerente: preenche (conservador) em vez de ficar pendente
                _emitir_tatami(o)
            else:
                _gt, _und, _comp = _preparar(o, "satin", o.geometry)
                sres = generate_satin(
                    SatinRequest(
                        polygon=_gt,
                        centerline_mm=[list(p) for p in cl],
                        width_profile=o.analysis.get("width_profile"),
                        branched=bool(o.analysis.get("centerline_branched")),
                        settings=satin_settings,
                        object_id=o.id,
                        thread_color_id=o.thread_color_id,
                    )
                )
                if sres.stitch_count >= 4:
                    if o.thread_color_id != cor_atual:
                        commands.append(
                            EmbroideryCommand(
                                CommandType.COLOR_CHANGE, thread_color_id=o.thread_color_id
                            )
                        )
                        cor_atual = o.thread_color_id
                    elif algum_ponto_antes:
                        commands.append(EmbroideryCommand(CommandType.TRIM))

                    commands.extend(_und.commands)
                    underlay_stitch_total += _und.stitch_count
                    underlay_path_total += _und.path_length_mm
                    if _comp.changed:
                        compensated_object_count += 1
                    for _c in sres.commands:
                        _c.layer = "top"
                    commands.extend(sres.commands)

                    o.status = "PLANNED"
                    o.strategy = "satin_column"
                    if "PLANNING_PENDING" in o.warnings:
                        o.warnings.remove("PLANNING_PENDING")
                    if "CENTERLINE_UNAVAILABLE" in o.warnings:
                        o.warnings.remove("CENTERLINE_UNAVAILABLE")
                    o.warnings = sorted(set(o.warnings + sres.warnings))
                    o.stitch_summary = {
                        "strategy": "satin_column",
                        "stitch_count": sres.stitch_count,
                        "pair_count": sres.pair_count,
                        "width_min_mm": round(sres.width_min_mm, 3),
                        "width_avg_mm": round(sres.width_avg_mm, 3),
                        "width_max_mm": round(sres.width_max_mm, 3),
                        "spacing_mm": round(sres.spacing_mm, 4),
                        "split_count": sres.split_count,
                        "path_length_mm": round(sres.path_length_mm, 3),
                        "entry_point_mm": sres.entry_point_mm,
                        "exit_point_mm": sres.exit_point_mm,
                        "start_side": sres.start_side,
                        "end_side": sres.end_side,
                        "curve_adjustments": sres.curve_adjustments,
                        "taper_start": sres.taper_start,
                        "taper_end": sres.taper_end,
                        "min_mm": sres.metadata.get("min_stitch_mm"),
                        "avg_mm": sres.metadata.get("avg_stitch_mm"),
                        "max_mm": sres.metadata.get("max_stitch_mm"),
                        "rail_left": [
                            [round(x, 2), round(y, 2)]
                            for x, y in sres.rails["left"][:: max(1, len(sres.rails["left"]) // 40)]
                        ],
                        "rail_right": [
                            [round(x, 2), round(y, 2)]
                            for x, y in sres.rails["right"][:: max(1, len(sres.rails["right"]) // 40)]
                        ],
                    }
                    _somar_fase8(o, _und, _comp, sres.stitch_count)
                    satin_object_count += 1
                    satin_stitch_total += sres.stitch_count
                    satin_pair_total += sres.pair_count
                    satin_path_total += sres.path_length_mm
                    satin_split_total += sres.split_count
                    satin_widths.append(sres.width_avg_mm)
                    algum_ponto_antes = True
                else:
                    # satin nao pode ser gerado (largura/curvatura/comprimento) ->
                    # fallback conservador: preenche. Se nem o fill der, fica pendente
                    # e o bloqueio de export cuida disso.
                    o.warnings = sorted(set(o.warnings + sres.warnings))
                    _emitir_tatami(o)

        plan_items.append(
            PlanItem(
                object_id=o.id,
                strategy=o.strategy,
                parameters=o.parameters,
                note=None if o.status == "PLANNED" else "planejamento pendente",
            )
        )

    if commands:
        commands.append(EmbroideryCommand(CommandType.END))

    # ---- Fase 9: sequenciamento global ----------------------------------
    segmentos: dict[int, list[EmbroideryCommand]] = {}
    for c in commands:
        if c.type in (CommandType.STITCH, CommandType.JUMP) and c.object_id is not None:
            segmentos.setdefault(c.object_id, []).append(c)
    seq_settings = SequenceSettings(
        max_stitch_length_mm=rp.get("max_stitch_length_mm", 7.0),
    )
    seq = sequenciar(objetos, segmentos, seq_settings)
    seq_errors, seq_warnings = validar_sequencia_global(
        seq, objetos, len(paleta), seq_settings
    )
    global_commands = seq.commands
    for idx, oid in enumerate(seq.object_order):
        for o in objetos:
            if o.id == oid:
                o.stitch_summary["sequence_index"] = idx
                o.stitch_summary["sequence_direction"] = seq.directions.get(oid, "FORWARD")

    # ---- objetos nao planejados -> status / motivo especifico ------------
    for o in objetos:
        if o.strategy == "skip" or o.status == "PLANNED":
            continue
        if o.status == "PENDING":
            wl = set(o.warnings)
            if "SATIN_TOO_WIDE" in wl:
                motivo = "STROKE_EXCEEDS_SATIN_WIDTH"   # precisa split de colunas (nao implementado)
            elif "BRANCHED_CENTERLINE" in wl or o.analysis.get("centerline_branched"):
                motivo = "BRANCHED_GEOMETRY"
            elif {"SATIN_CENTERLINE_INVALID", "CENTERLINE_UNAVAILABLE"} & wl:
                motivo = "CENTERLINE_UNAVAILABLE"
            else:
                motivo = "UNSUPPORTED_GEOMETRY"
            o.status = "NEEDS_GEOMETRY_REVIEW"
            o.warnings = sorted(set(o.warnings + ["NEEDS_GEOMETRY_REVIEW", motivo]))

    needs_review_objs = [o for o in objetos if o.status == "NEEDS_GEOMETRY_REVIEW"]

    # ---- shape fidelity: a cobertura planejada representa a arte? --------
    _min_iou = float(rp.get("shape_fidelity_min_iou", 0.75))
    _region_geoms = [o.geometry for o in objetos if o.geometry is not None]
    _stitch_lines: list[list[tuple[float, float]]] = []
    _cur: list[tuple[float, float]] = []
    _cur_oid = None
    for _c in commands:
        if _c.type == CommandType.STITCH and (_c.layer or "top") == "top":
            if _c.object_id != _cur_oid and _cur:
                _stitch_lines.append(_cur)
                _cur = []
            _cur_oid = _c.object_id
            if _c.x_mm is not None and _c.y_mm is not None:
                _cur.append((_c.x_mm, _c.y_mm))
        elif _cur:
            _stitch_lines.append(_cur)
            _cur = []
            _cur_oid = None
    if _cur:
        _stitch_lines.append(_cur)
    try:
        shape_fid = compute_shape_fidelity(
            _region_geoms, _stitch_lines, min_iou=_min_iou
        )
    except Exception as _e:  # noqa: BLE001
        shape_fid = None
        warnings_globais.append("SHAPE_FIDELITY_UNAVAILABLE")

    # ---- status geral / ready_for_export ---------------------------------
    relevantes = [o for o in objetos if o.strategy != "skip"]
    ready_for_export = bool(relevantes) and all(
        o.status == "PLANNED" for o in relevantes
    )
    fidelity_ok = shape_fid is None or shape_fid.ok
    ready_for_export = bool(
        ready_for_export and not needs_review_objs and fidelity_ok
    )
    sequence_ok = not seq_errors and "SEQUENCE_DEPENDENCY_CYCLE" not in seq.warnings
    ready_for_machine_export = bool(ready_for_export and sequence_ok)

    # ---- metricas ----------------------------------------------------------
    def conta(c: str) -> int:
        return sum(1 for o in objetos if o.analysis.get("classification") == c)

    avg_seg = sum(todos_segmentos) / len(todos_segmentos) if todos_segmentos else 0.0

    metadata = {
        "size_model": size_model.to_dict(),
        "shape_fidelity": shape_fid.to_dict() if shape_fid else None,
        "needs_geometry_review_count": len(needs_review_objs),
        "object_count": len(objetos),
        "line_candidate_count": conta("LINE_CANDIDATE"),
        "narrow_region_count": conta("NARROW_REGION"),
        "filled_region_count": conta("FILLED_REGION"),
        "too_small_count": conta("TOO_SMALL"),
        "too_complex_count": conta("TOO_COMPLEX"),
        "unknown_count": conta("UNKNOWN"),
        "command_count": len(commands),
        "running_object_count": running_object_count,
        "running_stitch_count": running_total,
        "running_path_length_mm": round(running_path_len, 3),
        "avg_stitch_length_mm": round(avg_seg, 3),
        "min_stitch_length_mm": round(min(todos_segmentos), 3) if todos_segmentos else 0.0,
        "max_stitch_length_mm": round(max(todos_segmentos), 3) if todos_segmentos else 0.0,
        "sharp_corner_count": sharp_total,
        "adaptive_points_added": adaptive_total,
        "closed_path_count": closed_total,
        "fill_object_count": fill_object_count,
        "fill_row_count": fill_row_total,
        "fill_stitch_count": fill_stitch_total,
        "fill_jump_count": fill_jump_total,
        "fill_area_mm2": round(fill_area_total, 3),
        "fill_path_length_mm": round(fill_path_total, 3),
        "internal_travel_mm": round(fill_travel_total, 3),
        "fill_angles_used": sorted(fill_angles),
        "satin_object_count": satin_object_count,
        "satin_stitch_count": satin_stitch_total,
        "satin_pair_count": satin_pair_total,
        "satin_path_length_mm": round(satin_path_total, 3),
        "satin_split_count": satin_split_total,
        "avg_satin_width_mm": round(sum(satin_widths) / len(satin_widths), 3) if satin_widths else 0.0,
        "max_satin_width_mm": round(max(satin_widths), 3) if satin_widths else 0.0,
        "satin_warning_count": sum(
            len([w for w in o.warnings if w.startswith("SATIN")]) for o in objetos
        ),
        "pending_object_count": sum(1 for o in objetos if o.status == "PENDING"),
        "ready_for_export": ready_for_export,
        "ready_for_machine_export": ready_for_machine_export,
        "physical_validation_pending": True,
        "sequence_ok": sequence_ok,
        "sequence_errors": seq_errors,
        "sequence_warnings": seq_warnings,
        "object_order": list(seq.object_order),
        "global_command_count": len(global_commands),
        "sequence_jump_count": seq.total_jump_count,
        "sequence_trim_count": seq.total_trim_count,
        "sequence_color_change_count": seq.total_color_changes,
        "sequence_travel_distance_mm": round(seq.travel_distance_mm, 3),
        "sequence_jump_distance_mm": round(seq.jump_distance_mm, 3),
        "sequence_stitched_travel_distance_mm": round(seq.stitched_travel_distance_mm, 3),
        "sequence_naive_cost": round(seq.naive_cost, 3),
        "sequence_optimized_cost": round(seq.optimized_cost, 3),
        "sequence_optimization_gain_pct": round(seq.optimization_gain_pct, 2),
        "estimated_machine_time_seconds": round(seq.estimated_machine_time_seconds, 1),
        "estimated_machine_time_status": "UNVERIFIED_ESTIMATE",
        "sequence_final_position_mm": seq.final_position_mm,
        "sequence_metrics": seq.to_dict(),
        "underlay_stitch_count": underlay_stitch_total,
        "underlay_path_length_mm": round(underlay_path_total, 3),
        "top_stitch_count": running_total + fill_stitch_total + satin_stitch_total,
        "total_stitch_count": (
            running_total + fill_stitch_total + satin_stitch_total + underlay_stitch_total
        ),
        "compensated_object_count": compensated_object_count,
        "fabric_type": (_rp_obj.fabric.fabric_type if _rp_obj.fabric else fabric),
        "fabric_preset_version": (_rp_obj.fabric.preset_version if _rp_obj.fabric else None),
        "fabric_preset_physical_status": "UNVERIFIED",
        "fabric_preset_resolved_from": (
            _rp_obj.fabric.resolved_from if _rp_obj.fabric else None
        ),
        "preset_versions": {
            "fabric": (_rp_obj.fabric.preset_version if _rp_obj.fabric else None),
            "digitizing": preset_version,
        },
        "warning_count": sum(len(o.warnings) for o in objetos) + len(warnings_globais),
        "global_warnings": sorted(set(warnings_globais)),
        "fabric": fabric,
        "style": style,
        "art_type": art_type,
        "resolved_parameters": rp,
        "build_ms": round((time.perf_counter() - t0) * 1000, 1),
        "objects_debug": [
            {
                "id": o.id,
                "classification": o.analysis.get("classification"),
                "strategy": o.strategy,
                "status": o.status,
                "area_mm2": round(o.analysis.get("area_mm2", 0.0), 1),
                "angle_deg": o.stitch_summary.get("angle_deg"),
                "row_count": o.stitch_summary.get("row_count", 0),
                "jump_count": o.stitch_summary.get("jump_count", 0),
                "pair_count": o.stitch_summary.get("pair_count", 0),
                "split_count": o.stitch_summary.get("split_count", 0),
                "width_min_mm": o.stitch_summary.get("width_min_mm"),
                "width_avg_mm": o.stitch_summary.get("width_avg_mm"),
                "width_max_mm": o.stitch_summary.get("width_max_mm"),
                "spacing_mm": o.stitch_summary.get("spacing_mm"),
                "length_mm": o.stitch_summary.get("path_length_mm", 0.0),
                "stitch_count": o.stitch_summary.get("stitch_count", 0),
                "min_mm": o.stitch_summary.get("min_mm"),
                "avg_mm": o.stitch_summary.get("avg_mm"),
                "max_mm": o.stitch_summary.get("max_mm"),
                "fabric_preset": o.stitch_summary.get("fabric_preset"),
                "pull_compensation_mm": o.stitch_summary.get("pull_compensation_mm"),
                "underlay_strategy": o.stitch_summary.get("underlay_strategy", []),
                "underlay_stitch_count": o.stitch_summary.get("underlay_stitch_count", 0),
                "top_stitch_count": o.stitch_summary.get("top_stitch_count", 0),
                "total_stitch_count": o.stitch_summary.get("total_stitch_count", 0),
                "sequence_index": o.stitch_summary.get("sequence_index"),
                "sequence_direction": o.stitch_summary.get("sequence_direction", "FORWARD"),
                "entry_point_mm": o.stitch_summary.get("entry_point_mm"),
                "exit_point_mm": o.stitch_summary.get("exit_point_mm"),
                "warnings": o.warnings,
            }
            for o in objetos
        ],
    }

    pchk = pattern_checksum(
        processed_checksum or _hash_artwork(processed_artwork),
        ct.width_mm,
        ct.height_mm,
        fabric,
        style,
        preset_version,
    )

    # checksum da sequencia: muda com geometria/preset/engine, NAO com maquina/formato
    seq_chk = hashlib.sha256(
        "|".join([
            pchk, EMBROIDERY_ENGINE_VERSION,
            ",".join(str(i) for i in seq.object_order),
            str(seq.total_jump_count), str(seq.total_trim_count),
            str(seq.total_color_changes), str(round(seq.travel_distance_mm, 2)),
        ]).encode("utf-8")
    ).hexdigest()
    metadata["sequence_checksum"] = seq_chk
    metadata["sequence_engine_version"] = EMBROIDERY_ENGINE_VERSION

    pattern = EmbroideryPattern(
        id=f"pattern-{pchk[:16]}",
        # dimensoes fisicas da ARTE VISIVEL (o que a usuaria pediu / ve),
        # nao do canvas (que pode ter espaco vazio em volta).
        width_mm=round(size_model.effective_width_mm, 4),
        height_mm=round(size_model.effective_height_mm, 4),
        palette=paleta,
        objects=objetos,
        commands=commands,
        global_commands=global_commands,
        metadata=metadata,
        image_engine_version=image_engine_version,
        embroidery_engine_version=EMBROIDERY_ENGINE_VERSION,
    )

    plan = EmbroideryPlan(objects=plan_items, resolved_parameters=rp)
    validation = validar_pattern(pattern)

    # ---- Fase 10: simulacao dos global_commands ------------------------
    from .commands import CommandType as _CT
    _gc = pattern.global_commands
    _gm = {
        "total_stitch_count": sum(1 for c in _gc if c.type == _CT.STITCH),
        "sequence_jump_count": sum(1 for c in _gc if c.type == _CT.JUMP),
        "sequence_trim_count": sum(1 for c in _gc if c.type == _CT.TRIM),
        "sequence_color_change_count": sum(1 for c in _gc if c.type == _CT.COLOR_CHANGE),
    }
    sim = simular_pattern(pattern, profile=MachineTimingProfile(), seq_metrics=_gm)
    sim_meta = sim.to_metadata()
    simulation_valid = bool(sim_meta["valid"]) if "valid" in sim_meta else not sim.errors
    sim_timeline = timeline_compacta(sim)

    seq_chk_val = metadata.get("sequence_checksum", "")
    simulation_checksum = hashlib.sha256(
        "|".join([
            seq_chk_val, SIMULATION_RENDERER_VERSION, TIMING_PROFILE_VERSION,
            str(sim.stitch_count), str(round(sim.total_seconds, 1)),
        ]).encode("utf-8")
    ).hexdigest()

    ready_for_machine_export = bool(
        ready_for_export and sequence_ok and simulation_valid
    )
    metadata["ready_for_machine_export"] = ready_for_machine_export
    metadata["simulation_ok"] = simulation_valid
    metadata["simulation_checksum"] = simulation_checksum
    metadata["simulation_engine_version"] = EMBROIDERY_ENGINE_VERSION
    metadata["simulation_metrics"] = {
        k: v for k, v in sim_meta.items()
        if k not in ("final_preview_png_base64", "final_preview_debug_png_base64")
    }
    metadata["estimated_machine_time_seconds"] = round(sim.total_seconds, 1)
    metadata["estimated_machine_time_status"] = "UNVERIFIED_DEFAULT"
    metadata["simulation_warnings"] = sim_meta.get("warnings", [])
    metadata["simulation_errors"] = sim_meta.get("errors", [])

    hoop_result = None
    if hoop_mm:
        hoop_result = validar_bastidor(
            size_model.effective_width_mm,
            size_model.effective_height_mm,
            float(hoop_mm[0]),
            float(hoop_mm[1]),
        ).to_dict()

    tech_png = preview_tecnico(pattern)
    tech_png_global = preview_tecnico(pattern, use_global=True)

    return {
        "schema_version": pattern.schema_version,
        "embroidery_engine_version": EMBROIDERY_ENGINE_VERSION,
        "checksum": pchk,
        "pattern": pattern.to_dict(),
        "plan": plan.to_dict(),
        "validation": validation.to_dict(),
        "sequence": seq.to_dict(),
        "sequence_validation": {"ok": not seq_errors, "errors": seq_errors,
                                "warnings": seq_warnings},
        "sequence_checksum": seq_chk,
        "metrics": metadata,
        "hoop": hoop_result,
        "tech_preview_png_base64": tech_png,
        "tech_preview_global_png_base64": tech_png_global,
        "simulation": {
            "ok": simulation_valid,
            "checksum": simulation_checksum,
            "metrics": metadata["simulation_metrics"],
            "warnings": sim_meta.get("warnings", []),
            "errors": sim_meta.get("errors", []),
            "timeline": sim_timeline,
        },
        "final_preview_png_base64": sim_meta.get("final_preview_png_base64", ""),
        "final_preview_debug_png_base64": sim_meta.get("final_preview_debug_png_base64", ""),
    }


def _interiores(geom):
    if geom.geom_type == "Polygon":
        return list(geom.interiors)
    out = []
    for p in geom.geoms:
        out.extend(p.interiors)
    return out


def _area_anel(ring) -> float:
    try:
        return Polygon(ring).area
    except Exception:  # noqa: BLE001
        return 0.0


def _hash_artwork(a: dict) -> str:
    return hashlib.sha256(
        json.dumps(a, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
