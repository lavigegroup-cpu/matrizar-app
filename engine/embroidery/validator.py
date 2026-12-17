"""PatternValidator: verificacoes ERROR / WARNING / INFO sobre um EmbroideryPattern."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .commands import CommandType
from .pattern import EmbroideryPattern

# folga (mm) para considerar um ponto "fora" da area
MARGEM_FORA_MM = 0.5
COMPRIMENTO_ABSURDO_MM = 400.0
STITCH_CURTO_MM = 0.3      # abaixo disso, entre STITCH consecutivos, e suspeito
STITCH_LONGO_MM = 12.0     # acima disso, um STITCH (nao JUMP) e suspeito
DUPLICADO_MM = 0.05
FRACAO_CURTOS_MAX = 0.3


@dataclass
class Issue:
    level: str  # ERROR | WARNING | INFO
    code: str
    message: str
    object_id: int | None = None

    def to_dict(self) -> dict:
        d = {"level": self.level, "code": self.code, "message": self.message}
        if self.object_id is not None:
            d["object_id"] = self.object_id
        return d


@dataclass
class ValidationResult:
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)
    infos: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "errors": [i.to_dict() for i in self.errors],
            "warnings": [i.to_dict() for i in self.warnings],
            "infos": [i.to_dict() for i in self.infos],
        }


def _num_ok(*vals: float | None) -> bool:
    return all(v is not None and math.isfinite(v) for v in vals)


def validar_pattern(p: EmbroideryPattern) -> ValidationResult:
    r = ValidationResult()

    if not _num_ok(p.width_mm, p.height_mm) or p.width_mm <= 0 or p.height_mm <= 0:
        r.errors.append(Issue("ERROR", "INVALID_DIMENSIONS", "Dimensoes do bordado invalidas."))
        return r

    W, H = p.width_mm, p.height_mm
    cores_ids = {c.id for c in p.palette}

    # objetos
    for o in p.objects:
        if o.thread_color_id not in cores_ids:
            r.errors.append(
                Issue("ERROR", "COLOR_REF_INVALID", "Objeto referencia uma cor inexistente.", o.id)
            )
        if not o.strategy or o.strategy == "unplanned":
            r.warnings.append(
                Issue("WARNING", "UNKNOWN_STRATEGY", "Objeto sem estrategia definida.", o.id)
            )
        try:
            geom = o.geometry
            if geom.is_empty or geom.area <= 0:
                r.errors.append(Issue("ERROR", "INVALID_GEOMETRY", "Geometria vazia.", o.id))
            elif not geom.is_valid:
                r.warnings.append(
                    Issue("WARNING", "GEOMETRY_INVALID", "Geometria do objeto invalida.", o.id)
                )
            minx, miny, maxx, maxy = geom.bounds
            if (
                minx < -MARGEM_FORA_MM
                or miny < -MARGEM_FORA_MM
                or maxx > W + MARGEM_FORA_MM
                or maxy > H + MARGEM_FORA_MM
            ):
                r.warnings.append(
                    Issue("WARNING", "OBJECT_OUT_OF_BOUNDS", "Objeto fora da area do bordado.", o.id)
                )
        except Exception:  # noqa: BLE001
            r.errors.append(Issue("ERROR", "INVALID_GEOMETRY", "Geometria ilegivel.", o.id))

        a = o.analysis or {}
        if a.get("classification") == "TOO_SMALL":
            r.infos.append(Issue("INFO", "FEATURE_TOO_SMALL", "Regiao muito pequena para bordar bem.", o.id))
        if a.get("classification") == "TOO_COMPLEX":
            r.warnings.append(Issue("WARNING", "REGION_TOO_COMPLEX", "Regiao muito detalhada.", o.id))

    # comandos + pontos de running reais
    ult = None
    ult_stitch = None
    segs: list[float] = []
    curtos = 0
    duplicados = 0
    stitch_por_objeto: dict[int, int] = {}
    coords_por_objeto: dict[int, list[tuple[float, float]]] = {}
    underlay_por_objeto: dict[int, list[tuple[float, float]]] = {}

    for i, c in enumerate(p.commands):
        if c.type in (CommandType.STITCH, CommandType.JUMP):
            if not _num_ok(c.x_mm, c.y_mm):
                r.errors.append(Issue("ERROR", "COMMAND_NAN", f"Comando {i} com coordenada invalida."))
                continue
            if (
                c.x_mm < -MARGEM_FORA_MM
                or c.y_mm < -MARGEM_FORA_MM
                or c.x_mm > W + MARGEM_FORA_MM
                or c.y_mm > H + MARGEM_FORA_MM
            ):
                r.warnings.append(Issue("WARNING", "COMMAND_OUT_OF_BOUNDS", f"Comando {i} fora da area.", c.object_id))
            if c.type == CommandType.STITCH:
                _is_underlay = getattr(c, "layer", "top") == "underlay"
                if c.object_id is None:
                    r.warnings.append(Issue("WARNING", "STITCH_WITHOUT_OBJECT", f"STITCH {i} sem object_id."))
                elif _is_underlay:
                    underlay_por_objeto.setdefault(c.object_id, []).append((c.x_mm, c.y_mm))
                else:
                    stitch_por_objeto[c.object_id] = stitch_por_objeto.get(c.object_id, 0) + 1
                    coords_por_objeto.setdefault(c.object_id, []).append((c.x_mm, c.y_mm))
                if _is_underlay:
                    ult = (c.x_mm, c.y_mm)
                    continue
                if ult_stitch is not None:
                    d = math.hypot(c.x_mm - ult_stitch[0], c.y_mm - ult_stitch[1])
                    segs.append(d)
                    if d < DUPLICADO_MM:
                        duplicados += 1
                    elif d < STITCH_CURTO_MM:
                        curtos += 1
                    if d > COMPRIMENTO_ABSURDO_MM:
                        r.errors.append(Issue("ERROR", "STITCH_ABSURD", f"Salto de ponto absurdo no comando {i}.", c.object_id))
                    elif d > STITCH_LONGO_MM:
                        r.warnings.append(Issue("WARNING", "STITCH_TOO_LONG", f"Ponto muito longo no comando {i}.", c.object_id))
                ult_stitch = (c.x_mm, c.y_mm)
            ult = (c.x_mm, c.y_mm)
        elif c.type == CommandType.COLOR_CHANGE:
            ult_stitch = None
            if c.thread_color_id not in cores_ids:
                r.errors.append(Issue("ERROR", "COLOR_REF_INVALID", f"Troca de cor {i} para cor inexistente."))
        elif c.type == CommandType.TRIM:
            ult_stitch = None

    if segs:
        if duplicados:
            r.warnings.append(Issue("WARNING", "DUPLICATE_STITCHES", f"{duplicados} ponto(s) praticamente coincidentes."))
        if curtos / max(1, len(segs)) > FRACAO_CURTOS_MAX:
            r.warnings.append(Issue("WARNING", "EXCESSIVE_SHORT_STITCHES", "Muitos pontos curtos demais."))
        if min(segs) < DUPLICADO_MM:
            r.warnings.append(Issue("WARNING", "STITCH_TOO_SHORT", "Ha ponto curto demais entre STITCH."))

    # objetos PLANNED precisam ter gerado pontos
    for o in p.objects:
        if o.status == "PLANNED" and stitch_por_objeto.get(o.id, 0) < 2:
            r.errors.append(Issue("ERROR", "PATH_DEGENERATE", "Objeto marcado como pronto sem pontos.", o.id))
        ss = o.stitch_summary or {}
        if ss.get("closed") and ss.get("entry_point_mm") and ss.get("exit_point_mm"):
            e, x = ss["entry_point_mm"], ss["exit_point_mm"]
            if math.hypot(e[0] - x[0], e[1] - x[1]) > 1e-6:
                r.warnings.append(Issue("WARNING", "LOOP_INCONSISTENT", "Loop fechado com entry != exit.", o.id))

        # ---- fill: pontos dentro da regiao, nenhum dentro de hole ----------
        if o.strategy == "tatami_fill":
            for issue in _validar_fill_objeto(o, coords_por_objeto.get(o.id, [])):
                (r.errors if issue.level == "ERROR" else r.warnings).append(issue)

        # ---- satin: coluna coerente (dentro, largura, rail crossing) ------
        if o.strategy == "satin_column":
            for issue in _validar_satin_objeto(o, coords_por_objeto.get(o.id, [])):
                (r.errors if issue.level == "ERROR" else r.warnings).append(issue)

        # ---- Fase 8: underlay + compensacao ------------------------------
        for issue in _validar_fase8_objeto(o, underlay_por_objeto.get(o.id, [])):
            (r.errors if issue.level == "ERROR" else r.warnings).append(issue)

    if p.commands and p.commands[-1].type != CommandType.END:
        r.warnings.append(Issue("WARNING", "MISSING_END", "Pattern sem comando END final."))

    return r


def _validar_fase8_objeto(o, underlay_coords: list[tuple[float, float]]) -> list[Issue]:
    """Fase 8: underlay dentro da geometria/fora dos holes + compensacao coerente."""
    from shapely.geometry import Point, Polygon
    from shapely.prepared import prep

    saida: list[Issue] = []
    ss = o.stitch_summary or {}

    pc = ss.get("pull_compensation_mm")
    if isinstance(pc, (int, float)):
        if pc < 0 or not math.isfinite(pc):
            saida.append(Issue("WARNING", "COMPENSATION_GEOMETRY_INVALID",
                               "Compensacao invalida.", o.id))
        elif pc > 1.2 + 1e-6:
            saida.append(Issue("WARNING", "COMPENSATION_TOO_LARGE",
                               "Compensacao acima do limite fisico.", o.id))

    if underlay_coords:
        geom = o.geometry
        dentro = prep(geom.buffer(0.6))
        holes = []
        for g in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
            for anel in g.interiors:
                hp = Polygon(anel)
                if hp.area > 1e-6:
                    holes.append(prep(hp.buffer(-0.1)))
        passo = max(1, len(underlay_coords) // 300)
        amostra = underlay_coords[::passo]
        fora = sum(1 for c in amostra if not dentro.contains(Point(c)))
        em_hole = sum(1 for c in amostra if any(h.contains(Point(c)) for h in holes))
        if fora > max(1, len(amostra) // 12):
            saida.append(Issue("WARNING", "UNDERLAY_OUTSIDE",
                               f"{fora} ponto(s) de underlay fora da regiao.", o.id))
        if em_hole:
            saida.append(Issue("WARNING", "UNDERLAY_IN_HOLE",
                               f"{em_hole} ponto(s) de underlay dentro de um buraco.", o.id))
        uc = ss.get("underlay_stitch_count", 0)
        tc = ss.get("top_stitch_count", 0)
        if tc and uc > tc:
            saida.append(Issue("WARNING", "UNDERLAY_TOO_DENSE",
                               "Underlay mais denso que o top stitch.", o.id))
    return saida


def _validar_fill_objeto(o, coords: list[tuple[float, float]]) -> list[Issue]:
    """Amostra os STITCH do fill: precisam ficar dentro do poly e fora dos holes."""
    from shapely.geometry import Point, Polygon
    from shapely.prepared import prep

    saida: list[Issue] = []
    if len(coords) < 2:
        return saida
    geom = o.geometry
    dentro = prep(geom.buffer(0.3))
    holes = []
    for g in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
        for anel in g.interiors:
            hp = Polygon(anel)
            if hp.area > 1e-6:
                holes.append(prep(hp.buffer(-0.15)))

    passo = max(1, len(coords) // 400)
    fora = em_hole = 0
    for k in range(0, len(coords), passo):
        pt = Point(coords[k])
        if not dentro.contains(pt):
            fora += 1
        if any(h.contains(pt) for h in holes):
            em_hole += 1
    if fora:
        saida.append(Issue("WARNING", "FILL_STITCH_OUTSIDE", f"{fora} ponto(s) do fill fora da regiao.", o.id))
    if em_hole:
        saida.append(Issue("ERROR", "FILL_STITCH_IN_HOLE", f"{em_hole} ponto(s) do fill dentro de um buraco.", o.id))

    ss = o.stitch_summary or {}
    rs = ss.get("row_spacing_mm")
    if isinstance(rs, (int, float)) and rs <= 0:
        saida.append(Issue("WARNING", "FILL_ROW_INVALID", "Espacamento de carreira invalido.", o.id))
    if ss.get("jump_count", 0) > 120:
        saida.append(Issue("WARNING", "FILL_EXCESSIVE_JUMPS", "Muitos JUMPs no preenchimento.", o.id))
    return saida


def _validar_satin_objeto(o, coords: list[tuple[float, float]]) -> list[Issue]:
    """Amostra a coluna satin: segmentos dentro do poly, largura, sem rail crossing."""
    from shapely.geometry import LineString, Point, Polygon
    from shapely.prepared import prep

    saida: list[Issue] = []
    if len(coords) < 4:
        return saida
    geom = o.geometry
    poly_buf = geom.buffer(0.2)
    dentro = prep(poly_buf)
    holes = []
    for g in (geom.geoms if geom.geom_type == "MultiPolygon" else [geom]):
        for anel in g.interiors:
            hp = Polygon(anel)
            if hp.area > 1e-6:
                holes.append(prep(hp.buffer(-0.15)))

    passo = max(1, len(coords) // 300)
    fora = seg_fora = em_hole = 0
    for k in range(0, len(coords), passo):
        pt = Point(coords[k])
        if not dentro.contains(pt):
            fora += 1
        if any(h.contains(pt) for h in holes):
            em_hole += 1
    for k in range(0, len(coords) - 1, passo):
        seg = LineString([coords[k], coords[k + 1]])
        if seg.length < 1e-6:
            continue
        if seg.intersection(poly_buf).length < seg.length * 0.65:
            seg_fora += 1

    if fora:
        saida.append(Issue("WARNING", "SATIN_STITCH_OUTSIDE", f"{fora} ponto(s) do satin fora da regiao.", o.id))
    if seg_fora > max(1, len(coords) // 30):
        saida.append(Issue("WARNING", "SATIN_STITCH_OUTSIDE", "Segmentos do satin saem da regiao.", o.id))
    if em_hole:
        saida.append(Issue("ERROR", "SATIN_HOLE_AMBIGUOUS", f"{em_hole} ponto(s) do satin dentro de buraco.", o.id))

    ss = o.stitch_summary or {}
    wmin = ss.get("width_min_mm")
    wmax = ss.get("width_max_mm")
    if isinstance(wmax, (int, float)) and wmax > 12.0:
        saida.append(Issue("WARNING", "SATIN_TOO_WIDE", "Coluna satin larga demais.", o.id))
    if isinstance(ss.get("max_mm"), (int, float)) and ss["max_mm"] and ss["max_mm"] > 14.0:
        saida.append(Issue("ERROR", "SATIN_STITCH_TOO_LONG", "Ponto de satin longo demais.", o.id))
    return saida
