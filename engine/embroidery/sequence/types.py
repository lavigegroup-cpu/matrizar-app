"""Tipos do sequenciador global (Fase 9). Nada aqui recalcula pontos internos."""
from __future__ import annotations

from dataclasses import dataclass, field

# custos heuristicos — NAO calibrados por maquina (UNVERIFIED_WEIGHTS)
DEFAULT_DISTANCE_COST = 1.0        # por mm de deslocamento sem bordar
DEFAULT_JUMP_COST = 8.0            # por JUMP inserido
DEFAULT_TRIM_COST = 40.0          # por TRIM inserido
DEFAULT_COLOR_CHANGE_COST = 120.0 # por COLOR_CHANGE inserido

# estimativa de tempo — UNVERIFIED_ESTIMATE
REF_STITCHES_PER_SEC = 130.0      # velocidade de referencia (nao e de uma maquina real)
REF_JUMP_SEC = 0.15
REF_TRIM_SEC = 1.4
REF_COLOR_CHANGE_SEC = 6.0


@dataclass
class SequenceSettings:
    optimize_distance: bool = True
    group_same_color: bool = True
    allow_safe_travel_stitch: bool = True
    max_travel_stitch_mm: float = 3.0
    trim_threshold_mm: float = 8.0
    jump_trim_threshold_mm: float = 8.0
    preserve_object_dependencies: bool = True
    preserve_layer_order: bool = True
    color_change_cost: float = DEFAULT_COLOR_CHANGE_COST
    trim_cost: float = DEFAULT_TRIM_COST
    jump_cost: float = DEFAULT_JUMP_COST
    distance_cost: float = DEFAULT_DISTANCE_COST
    max_stitch_length_mm: float = 7.0
    ref_stitches_per_sec: float = REF_STITCHES_PER_SEC


@dataclass
class SequenceConstraint:
    before_object_id: int
    after_object_id: int
    reason: str = "order_hint"
    priority: int = 0


@dataclass
class ColorGroup:
    thread_color_id: int
    object_ids: list[int] = field(default_factory=list)
    dependencies: list[SequenceConstraint] = field(default_factory=list)


@dataclass
class ObjectRouteCandidate:
    object_id: int
    direction: str            # "FORWARD" | "REVERSE"
    entry_mm: list[float]
    exit_mm: list[float]
    can_reverse: bool


@dataclass
class GlobalSequenceResult:
    object_order: list[int]
    commands: list                # list[EmbroideryCommand]
    total_stitch_count: int = 0
    total_jump_count: int = 0
    total_trim_count: int = 0
    total_color_changes: int = 0
    travel_distance_mm: float = 0.0
    jump_distance_mm: float = 0.0
    stitched_travel_distance_mm: float = 0.0
    total_path_length_mm: float = 0.0
    estimated_sequence_cost: float = 0.0
    naive_cost: float = 0.0
    optimized_cost: float = 0.0
    optimization_gain_pct: float = 0.0
    estimated_machine_time_seconds: float = 0.0
    final_position_mm: list[float] | None = None
    directions: dict = field(default_factory=dict)   # object_id -> "FORWARD"/"REVERSE"
    transitions: list = field(default_factory=list)  # debug: [{from,to,dist,kind,trim}]
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "object_order": list(self.object_order),
            "total_stitch_count": self.total_stitch_count,
            "total_jump_count": self.total_jump_count,
            "total_trim_count": self.total_trim_count,
            "total_color_changes": self.total_color_changes,
            "travel_distance_mm": round(self.travel_distance_mm, 3),
            "jump_distance_mm": round(self.jump_distance_mm, 3),
            "stitched_travel_distance_mm": round(self.stitched_travel_distance_mm, 3),
            "total_path_length_mm": round(self.total_path_length_mm, 3),
            "estimated_sequence_cost": round(self.estimated_sequence_cost, 3),
            "naive_cost": round(self.naive_cost, 3),
            "optimized_cost": round(self.optimized_cost, 3),
            "optimization_gain_pct": round(self.optimization_gain_pct, 2),
            "estimated_machine_time_seconds": round(self.estimated_machine_time_seconds, 1),
            "final_position_mm": self.final_position_mm,
            "directions": {str(k): v for k, v in self.directions.items()},
            "warnings": sorted(set(self.warnings)),
            "metadata": self.metadata,
        }
