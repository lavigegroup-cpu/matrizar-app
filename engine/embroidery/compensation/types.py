"""Contratos da compensacao de tracao (pull compensation). Tudo em milimetros."""
from __future__ import annotations

from dataclasses import dataclass, field

# teto global — nunca aceitar valor arbitrariamente grande
MAX_PULL_COMPENSATION_MM = 1.2


@dataclass
class CompensationSettings:
    pull_compensation_mm: float = 0.0
    max_pull_compensation_mm: float = MAX_PULL_COMPENSATION_MM
    epsilon_mm: float = 0.05
    min_hole_area_mm2: float = 0.8   # abaixo disto o hole "colapsou"

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class CompensationResult:
    original_geometry: object          # shapely Polygon/MultiPolygon
    compensated_geometry: object       # idem
    compensation_mm: float
    changed: bool
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "compensation_mm": round(self.compensation_mm, 4),
            "changed": self.changed,
            "warnings": list(self.warnings),
            "metadata": self.metadata,
        }
