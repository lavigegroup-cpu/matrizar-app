"""Aplica pull compensation na geometria de bordado (NAO na imagem/ProcessedArtwork)."""
from __future__ import annotations

from shapely.geometry import MultiPolygon, Polygon

from .polygon_offset import contar_holes, offset_poligono
from .types import CompensationResult, CompensationSettings


def compensar(
    geom: Polygon | MultiPolygon,
    kind: str,
    settings: CompensationSettings,
) -> CompensationResult:
    """kind: 'satin' | 'fill' | 'running'. Running = identidade."""
    pc = float(settings.pull_compensation_mm)
    warnings: list[str] = []

    if pc > settings.max_pull_compensation_mm + 1e-9:
        warnings.append("COMPENSATION_TOO_LARGE")
        pc = settings.max_pull_compensation_mm

    # running: sem compensacao
    if kind == "running" or abs(pc) < settings.epsilon_mm:
        return CompensationResult(
            original_geometry=geom, compensated_geometry=geom,
            compensation_mm=0.0, changed=False, warnings=warnings,
            metadata={"kind": kind},
        )

    holes_antes = contar_holes(geom)
    novo, motivo = offset_poligono(geom, pc, settings.epsilon_mm)
    if novo is None:
        warnings.append("COMPENSATION_GEOMETRY_INVALID")
        return CompensationResult(
            original_geometry=geom, compensated_geometry=geom,
            compensation_mm=0.0, changed=False, warnings=warnings,
            metadata={"kind": kind, "motivo": motivo},
        )

    holes_depois = contar_holes(novo)
    # compensacao (expansao do corpo) encolhe os holes — se algum sumir/ficar minusculo, avisa
    colapsou = len(holes_depois) < len(holes_antes) or any(
        a < settings.min_hole_area_mm2 for a in holes_depois
    )
    if holes_antes and colapsou:
        warnings.append("COMPENSATION_HOLE_COLLAPSED")

    return CompensationResult(
        original_geometry=geom,
        compensated_geometry=novo,
        compensation_mm=pc,
        changed=True,
        warnings=warnings,
        metadata={
            "kind": kind,
            "holes_antes": len(holes_antes),
            "holes_depois": len(holes_depois),
            "area_antes": round(geom.area, 3),
            "area_depois": round(novo.area, 3),
        },
    )
