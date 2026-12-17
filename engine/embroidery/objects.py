"""EmbroideryObject: uma regiao bordavel + sua analise + estrategia candidata."""
from __future__ import annotations

from dataclasses import dataclass, field

from shapely.geometry import MultiPolygon, Polygon

from .geometry import dict_para_polygon, polygon_para_dict

ROLES = ("line", "narrow_region", "filled_region", "unknown")
STRATEGIES = (
    "unplanned",
    "running_candidate",
    "running_centerline",
    "running_outline",
    "satin_candidate",
    "satin_column",
    "fill_candidate",
    "tatami_fill",
    "skip",
)
# status de planejamento do objeto (Fase 5+)
STATUS = ("PLANNED", "PARTIALLY_PLANNED", "PENDING", "SKIPPED", "ERROR")


@dataclass
class EmbroideryObject:
    id: int
    source_region_id: int
    thread_color_id: int
    color_hex: str
    role: str
    strategy: str
    order_hint: int
    bbox_mm: list[float]
    geometry: Polygon | MultiPolygon
    analysis: dict = field(default_factory=dict)
    parameters: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    status: str = "PENDING"
    stitch_summary: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "source_region_id": self.source_region_id,
            "thread_color_id": self.thread_color_id,
            "color_hex": self.color_hex,
            "role": self.role,
            "strategy": self.strategy,
            "status": self.status,
            "order_hint": self.order_hint,
            "bbox_mm": [round(v, 3) for v in self.bbox_mm],
            "geometry": polygon_para_dict(self.geometry),
            "analysis": self.analysis,
            "parameters": self.parameters,
            "stitch_summary": self.stitch_summary,
            "warnings": list(self.warnings),
        }

    @staticmethod
    def from_dict(d: dict) -> "EmbroideryObject":
        return EmbroideryObject(
            id=int(d["id"]),
            source_region_id=int(d["source_region_id"]),
            thread_color_id=int(d["thread_color_id"]),
            color_hex=d.get("color_hex", "#000000"),
            role=d["role"],
            strategy=d["strategy"],
            order_hint=int(d.get("order_hint", 0)),
            bbox_mm=list(d["bbox_mm"]),
            geometry=dict_para_polygon(d["geometry"]),
            analysis=d.get("analysis", {}),
            parameters=d.get("parameters", {}),
            warnings=list(d.get("warnings", [])),
            status=d.get("status", "PENDING"),
            stitch_summary=d.get("stitch_summary", {}),
        )
