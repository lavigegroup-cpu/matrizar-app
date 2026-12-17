"""Contratos do gerador de running stitch (Fase 5). Tudo em milimetros."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from ..geometry import StitchPoint


class SeamStrategy(str, Enum):
    LOW_CURVATURE = "low_curvature"
    LEFTMOST = "leftmost"
    PATH_START = "path_start"


class EntryStrategy(str, Enum):
    START_OF_PATH = "start_of_path"
    LOW_CURVATURE = "low_curvature"
    NEAREST_BBOX_CORNER = "nearest_bbox_corner"


class RunKind(str, Enum):
    SINGLE = "single"
    DOUBLE = "double"
    TRIPLE = "triple"


@dataclass
class RunningSettings:
    target_stitch_length_mm: float = 2.2
    min_stitch_length_mm: float = 0.8
    max_stitch_length_mm: float = 4.0
    corner_angle_threshold_deg: float = 35.0
    sharp_corner_threshold_deg: float = 150.0
    curve_adaptation_enabled: bool = True
    curve_gain: float = 0.6
    min_curve_target_frac: float = 0.45
    max_curve_deviation_mm: float = 0.4
    closed_path_seam_strategy: SeamStrategy = SeamStrategy.LOW_CURVATURE
    epsilon_mm: float = 0.05

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["closed_path_seam_strategy"] = self.closed_path_seam_strategy.value
        return d


@dataclass
class RunningStitchRequest:
    path_mm: list[list[float]]
    closed: bool = False
    settings: RunningSettings = field(default_factory=RunningSettings)
    entry_strategy: EntryStrategy = EntryStrategy.START_OF_PATH
    exit_strategy: EntryStrategy = EntryStrategy.START_OF_PATH
    run_kind: RunKind = RunKind.SINGLE
    reverse: bool = False
    emit_initial_jump: bool = True
    object_id: int | None = None
    thread_color_id: int | None = None
    previous_position_mm: list[float] | None = None  # reservado p/ sequenciamento futuro


@dataclass
class RunningStitchResult:
    points: list[StitchPoint]
    commands: list  # list[EmbroideryCommand]
    path_length_mm: float
    stitch_count: int
    min_actual_length_mm: float
    max_actual_length_mm: float
    avg_actual_length_mm: float
    p50_length_mm: float
    p95_length_mm: float
    entry_point_mm: list[float]
    exit_point_mm: list[float]
    seam_index: int | None
    seam_strategy: str | None
    max_curvature: float
    avg_curvature: float
    adaptive_points_added: int
    sharp_corner_count: int
    max_path_deviation_mm: float
    mean_path_deviation_mm: float
    closed: bool
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "points": [p.to_dict() for p in self.points],
            "path_length_mm": round(self.path_length_mm, 4),
            "stitch_count": self.stitch_count,
            "min_actual_length_mm": round(self.min_actual_length_mm, 4),
            "max_actual_length_mm": round(self.max_actual_length_mm, 4),
            "avg_actual_length_mm": round(self.avg_actual_length_mm, 4),
            "p50_length_mm": round(self.p50_length_mm, 4),
            "p95_length_mm": round(self.p95_length_mm, 4),
            "entry_point_mm": [round(v, 4) for v in self.entry_point_mm],
            "exit_point_mm": [round(v, 4) for v in self.exit_point_mm],
            "seam_index": self.seam_index,
            "seam_strategy": self.seam_strategy,
            "max_curvature": round(self.max_curvature, 5),
            "avg_curvature": round(self.avg_curvature, 5),
            "adaptive_points_added": self.adaptive_points_added,
            "sharp_corner_count": self.sharp_corner_count,
            "max_path_deviation_mm": round(self.max_path_deviation_mm, 4),
            "mean_path_deviation_mm": round(self.mean_path_deviation_mm, 4),
            "closed": self.closed,
            "warnings": list(self.warnings),
            "metadata": self.metadata,
        }
