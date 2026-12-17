"""Contratos do underlay (camada base sob o top stitching). Tudo em milimetros."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class UnderlayStrategy(str, Enum):
    NONE = "none"
    CENTER_WALK = "center_walk"
    EDGE_WALK = "edge_walk"
    ZIGZAG = "zigzag"
    LIGHT_FILL = "light_fill"


@dataclass
class UnderlaySettings:
    strategies: list[str] = field(default_factory=list)   # ordem de aplicacao
    stitch_length_mm: float = 2.5          # passo dos "walks" (independente do top)
    inset_mm: float = 0.6                  # afastamento da borda p/ edge walk / zigzag
    zigzag_spacing_mm: float = 1.8         # avanco longitudinal do zigzag underlay
    zigzag_width_factor: float = 0.8       # fracao da largura do satin
    fill_row_spacing_mm: float = 1.6       # tatami leve (mais espacado que o top)
    fill_angle_offset_deg: float = 90.0    # relativo ao angulo do top fill
    max_stitch_length_mm: float = 5.0
    epsilon_mm: float = 0.05

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class UnderlayResult:
    commands: list  # list[EmbroideryCommand], todos layer="underlay"
    stitch_count: int
    path_length_mm: float
    layers: list[str]
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "stitch_count": self.stitch_count,
            "path_length_mm": round(self.path_length_mm, 4),
            "layers": list(self.layers),
            "warnings": list(self.warnings),
            "metadata": self.metadata,
        }
