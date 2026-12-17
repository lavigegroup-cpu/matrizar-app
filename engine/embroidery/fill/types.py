"""Contratos do gerador de fill / tatami (Fase 6). Tudo em milimetros."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from shapely.geometry import MultiPolygon, Polygon

from ..geometry import StitchPoint


class TravelStrategy(str, Enum):
    EDGE_CONNECT_IF_SAFE = "edge_connect_if_safe"
    JUMP_IF_GAP = "jump_if_gap"


class AngleMode(str, Enum):
    FIXED = "fixed"
    AUTO = "auto"


@dataclass
class FillSettings:
    # ESPACAMENTO ENTRE CARREIRAS (nao e comprimento de ponto!)
    row_spacing_mm: float = 0.42
    # comprimento do ponto AO LONGO da carreira
    target_stitch_length_mm: float = 3.0
    min_stitch_length_mm: float = 1.0
    max_stitch_length_mm: float = 4.5
    angle_deg: float = 0.0
    angle_mode: AngleMode = AngleMode.FIXED
    alternate_rows: bool = True
    stagger_enabled: bool = True
    stagger_fraction: float = 0.5
    travel_strategy: TravelStrategy = TravelStrategy.EDGE_CONNECT_IF_SAFE
    max_internal_travel_mm: float = 8.0
    epsilon_mm: float = 0.05
    # limites de seguranca
    min_region_mm2: float = 9.0
    min_width_mm: float = 1.8
    max_stitches_per_object: int = 40000

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["angle_mode"] = self.angle_mode.value
        d["travel_strategy"] = self.travel_strategy.value
        return d


@dataclass
class FillRequest:
    polygon: Polygon | MultiPolygon
    settings: FillSettings = field(default_factory=FillSettings)
    object_id: int | None = None
    thread_color_id: int | None = None
    reverse: bool = False
    previous_position_mm: list[float] | None = None  # reservado p/ sequenciador futuro


@dataclass
class FillResult:
    commands: list  # list[EmbroideryCommand]
    points: list[StitchPoint]
    row_count: int
    stitch_count: int
    jump_count: int
    fill_area_mm2: float
    path_length_mm: float
    internal_travel_mm: float
    entry_point_mm: list[float]
    exit_point_mm: list[float]
    angle_deg: float
    row_spacing_mm: float
    min_stitch_length_mm: float
    avg_stitch_length_mm: float
    max_stitch_length_mm: float
    rows: list  # list[list[tuple[float,float]]] — pontos por carreira (frame original)
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "points": [p.to_dict() for p in self.points],
            "row_count": self.row_count,
            "stitch_count": self.stitch_count,
            "jump_count": self.jump_count,
            "fill_area_mm2": round(self.fill_area_mm2, 4),
            "path_length_mm": round(self.path_length_mm, 4),
            "internal_travel_mm": round(self.internal_travel_mm, 4),
            "entry_point_mm": [round(v, 4) for v in self.entry_point_mm],
            "exit_point_mm": [round(v, 4) for v in self.exit_point_mm],
            "angle_deg": round(self.angle_deg, 3),
            "row_spacing_mm": round(self.row_spacing_mm, 4),
            "min_stitch_length_mm": round(self.min_stitch_length_mm, 4),
            "avg_stitch_length_mm": round(self.avg_stitch_length_mm, 4),
            "max_stitch_length_mm": round(self.max_stitch_length_mm, 4),
            "warnings": list(self.warnings),
            "metadata": self.metadata,
        }
