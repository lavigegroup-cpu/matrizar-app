"""Contratos do gerador de satin (Fase 7). Tudo em milimetros."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from shapely.geometry import MultiPolygon, Polygon

from ..geometry import StitchPoint


class CornerStrategy(str, Enum):
    FAN = "fan"                 # distribui pontos em leque no vertice
    COMPRESS_INNER = "compress_inner"


class StartSide(str, Enum):
    LEFT_FIRST = "left_first"
    RIGHT_FIRST = "right_first"
    AUTO = "auto"


@dataclass
class SatinSettings:
    # avanco longitudinal entre penetracoes alternadas (NAO e a largura!)
    spacing_mm: float = 0.4
    min_spacing_mm: float = 0.2
    max_spacing_mm: float = 0.8
    min_width_mm: float = 1.0
    preferred_max_width_mm: float = 6.0
    hard_max_width_mm: float = 9.0
    curve_adaptation_enabled: bool = True
    curve_gain: float = 0.9
    curve_spacing_factor: float = 0.55   # fracao minima do spacing em curva fechada
    corner_strategy: CornerStrategy = CornerStrategy.FAN
    corner_angle_threshold_deg: float = 30.0
    sharp_turn_threshold_deg: float = 100.0
    split_enabled: bool = True
    split_threshold_mm: float = 5.0
    split_stitch_length_mm: float = 4.0
    max_stitch_length_mm: float = 7.0
    min_stitch_length_mm: float = 0.5
    taper_width_frac: float = 0.35        # abaixo disto (x min_width) vira ponta
    epsilon_mm: float = 0.05
    max_stitches_per_object: int = 20000

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["corner_strategy"] = self.corner_strategy.value
        return d


@dataclass
class SatinRequest:
    polygon: Polygon | MultiPolygon
    centerline_mm: list[list[float]]
    width_profile: list[float] | None = None
    branched: bool = False
    settings: SatinSettings = field(default_factory=SatinSettings)
    start_side: StartSide = StartSide.AUTO
    reverse: bool = False
    object_id: int | None = None
    thread_color_id: int | None = None
    previous_position_mm: list[float] | None = None


@dataclass
class SatinResult:
    commands: list  # list[EmbroideryCommand]
    points: list[StitchPoint]
    stitch_count: int
    pair_count: int
    width_min_mm: float
    width_avg_mm: float
    width_max_mm: float
    spacing_mm: float
    split_count: int
    path_length_mm: float
    entry_point_mm: list[float]
    exit_point_mm: list[float]
    start_side: str
    end_side: str
    curve_adjustments: int
    taper_start: bool
    taper_end: bool
    rails: dict  # {"left": [[x,y]...], "right": [[x,y]...]} — debug
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "points": [p.to_dict() for p in self.points],
            "stitch_count": self.stitch_count,
            "pair_count": self.pair_count,
            "width_min_mm": round(self.width_min_mm, 4),
            "width_avg_mm": round(self.width_avg_mm, 4),
            "width_max_mm": round(self.width_max_mm, 4),
            "spacing_mm": round(self.spacing_mm, 4),
            "split_count": self.split_count,
            "path_length_mm": round(self.path_length_mm, 4),
            "entry_point_mm": [round(v, 4) for v in self.entry_point_mm],
            "exit_point_mm": [round(v, 4) for v in self.exit_point_mm],
            "start_side": self.start_side,
            "end_side": self.end_side,
            "curve_adjustments": self.curve_adjustments,
            "taper_start": self.taper_start,
            "taper_end": self.taper_end,
            "warnings": list(self.warnings),
            "metadata": self.metadata,
        }
