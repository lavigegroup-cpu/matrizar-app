"""Comandos internos de bordado. Neutros — nenhum vinculo com DST/PES/JEF."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class CommandType(str, Enum):
    STITCH = "STITCH"
    JUMP = "JUMP"
    TRIM = "TRIM"
    COLOR_CHANGE = "COLOR_CHANGE"
    STOP = "STOP"
    END = "END"


@dataclass
class EmbroideryCommand:
    type: CommandType
    x_mm: float | None = None
    y_mm: float | None = None
    thread_color_id: int | None = None
    object_id: int | None = None
    # camada do ponto: "underlay" (base) ou "top" (ponto principal).
    # Patterns antigos sem `layer` assumem "top".
    layer: str = "top"
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d: dict = {"type": self.type.value}
        if self.x_mm is not None:
            d["x_mm"] = round(self.x_mm, 3)
        if self.y_mm is not None:
            d["y_mm"] = round(self.y_mm, 3)
        if self.thread_color_id is not None:
            d["thread_color_id"] = self.thread_color_id
        if self.object_id is not None:
            d["object_id"] = self.object_id
        if self.layer and self.layer != "top":
            d["layer"] = self.layer
        if self.metadata:
            d["metadata"] = self.metadata
        return d

    @staticmethod
    def from_dict(d: dict) -> "EmbroideryCommand":
        return EmbroideryCommand(
            type=CommandType(d["type"]),
            x_mm=d.get("x_mm"),
            y_mm=d.get("y_mm"),
            thread_color_id=d.get("thread_color_id"),
            object_id=d.get("object_id"),
            layer=d.get("layer", "top"),
            metadata=d.get("metadata", {}),
        )
