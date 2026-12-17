"""Tipos da simulacao (Fase 10). Interpreta EXCLUSIVAMENTE pattern.global_commands."""
from __future__ import annotations

from dataclasses import dataclass, field

# ---- perfil de tempo generico — NAO calibrado (UNVERIFIED_DEFAULT) ----
@dataclass
class MachineTimingProfile:
    stitches_per_minute: float = 750.0
    jump_speed_mm_per_second: float = 120.0
    trim_time_seconds: float = 1.4
    color_change_time_seconds: float = 6.0
    stop_time_seconds: float = 2.0
    acceleration_factor: float = 1.12   # penalidade global p/ aceleracao/desaceleracao
    verified: bool = False
    brand: str | None = None
    model: str | None = None


@dataclass
class SimulationState:
    current_x_mm: float = 0.0
    current_y_mm: float = 0.0
    current_thread_color_id: int | None = None
    current_object_id: int | None = None
    current_layer: str | None = None
    needle_down: bool = False
    trimmed: bool = True
    stitch_index: int = 0
    command_index: int = 0
    elapsed_seconds: float = 0.0

    def copia(self) -> "SimulationState":
        return SimulationState(**self.__dict__)

    def to_dict(self) -> dict:
        return {
            "x_mm": round(self.current_x_mm, 3),
            "y_mm": round(self.current_y_mm, 3),
            "thread_color_id": self.current_thread_color_id,
            "object_id": self.current_object_id,
            "layer": self.current_layer,
            "needle_down": self.needle_down,
            "trimmed": self.trimmed,
            "stitch_index": self.stitch_index,
            "command_index": self.command_index,
            "elapsed_seconds": round(self.elapsed_seconds, 4),
        }


@dataclass
class SimulationEvent:
    command_index: int
    type: str
    start_time: float
    end_time: float
    frm: list[float] | None
    to: list[float] | None
    object_id: int | None
    thread_color_id: int | None
    layer: str | None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = {
            "i": self.command_index,
            "t": self.type,
            "s": round(self.start_time, 4),
            "e": round(self.end_time, 4),
        }
        if self.frm is not None:
            d["f"] = [round(self.frm[0], 3), round(self.frm[1], 3)]
        if self.to is not None:
            d["p"] = [round(self.to[0], 3), round(self.to[1], 3)]
        if self.object_id is not None:
            d["o"] = self.object_id
        if self.thread_color_id is not None:
            d["c"] = self.thread_color_id
        if self.layer and self.layer != "top":
            d["l"] = self.layer
        if self.metadata:
            d["m"] = self.metadata
        return d


@dataclass
class Checkpoint:
    command_index: int
    event_index: int
    state: SimulationState

    def to_dict(self) -> dict:
        return {
            "command_index": self.command_index,
            "event_index": self.event_index,
            "state": self.state.to_dict(),
        }


@dataclass
class SimulationResult:
    events: list[SimulationEvent]
    checkpoints: list[Checkpoint]
    final_state: SimulationState
    total_seconds: float
    stitch_count: int = 0
    jump_count: int = 0
    trim_count: int = 0
    color_change_count: int = 0
    stop_count: int = 0
    top_stitch_count: int = 0
    underlay_stitch_count: int = 0
    jump_distance_mm: float = 0.0
    stitch_path_length_mm: float = 0.0
    bounds_mm: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0, 0.0])
    analysis: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    # ---- seek: estado aproximado por fracao [0,1] ou por tempo ----
    def seek_fraction(self, frac: float) -> SimulationState:
        frac = max(0.0, min(1.0, frac))
        alvo = frac * self.total_seconds
        return self.seek_time(alvo)

    def seek_time(self, t_seconds: float) -> SimulationState:
        if not self.events:
            return self.final_state.copia()
        t = max(0.0, min(self.total_seconds, t_seconds))
        cp = self.checkpoints[0]
        for c in self.checkpoints:
            if c.state.elapsed_seconds <= t:
                cp = c
            else:
                break
        st = cp.state.copia()
        for ev in self.events[cp.event_index:]:
            if ev.start_time > t:
                break
            if ev.to is not None:
                st.current_x_mm, st.current_y_mm = ev.to[0], ev.to[1]
            if ev.thread_color_id is not None:
                st.current_thread_color_id = ev.thread_color_id
            if ev.object_id is not None:
                st.current_object_id = ev.object_id
            if ev.layer:
                st.current_layer = ev.layer
            if ev.type == "STITCH":
                st.stitch_index += 1
            st.command_index = ev.command_index
            st.elapsed_seconds = min(ev.end_time, t)
        return st

    def to_metadata(self) -> dict:
        return {
            "stitch_count": self.stitch_count,
            "top_stitch_count": self.top_stitch_count,
            "underlay_stitch_count": self.underlay_stitch_count,
            "jump_count": self.jump_count,
            "trim_count": self.trim_count,
            "color_change_count": self.color_change_count,
            "stop_count": self.stop_count,
            "jump_distance_mm": round(self.jump_distance_mm, 3),
            "stitch_path_length_mm": round(self.stitch_path_length_mm, 3),
            "total_seconds": round(self.total_seconds, 2),
            "total_minutes": round(self.total_seconds / 60.0, 2),
            "timing_status": "UNVERIFIED_DEFAULT",
            "final_position_mm": [
                round(self.final_state.current_x_mm, 3),
                round(self.final_state.current_y_mm, 3),
            ],
            "bounds_mm": [round(v, 3) for v in self.bounds_mm],
            "event_count": len(self.events),
            "checkpoint_count": len(self.checkpoints),
            "analysis": self.analysis,
            "warnings": sorted(set(self.warnings)),
            "errors": sorted(set(self.errors)),
            **self.metadata,
        }
