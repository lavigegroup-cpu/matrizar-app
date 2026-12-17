"""EmbroideryPlan: decisoes de COMO cada objeto sera bordado.

Separado do EmbroideryPattern para permitir recalcular estrategias sem
reprocessar a imagem nem reconstruir a geometria.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PlanItem:
    object_id: int
    strategy: str
    parameters: dict = field(default_factory=dict)
    note: str | None = None

    def to_dict(self) -> dict:
        d = {"object_id": self.object_id, "strategy": self.strategy, "parameters": self.parameters}
        if self.note:
            d["note"] = self.note
        return d

    @staticmethod
    def from_dict(d: dict) -> "PlanItem":
        return PlanItem(
            object_id=int(d["object_id"]),
            strategy=d["strategy"],
            parameters=d.get("parameters", {}),
            note=d.get("note"),
        )


@dataclass
class EmbroideryPlan:
    objects: list[PlanItem] = field(default_factory=list)
    resolved_parameters: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "objects": [i.to_dict() for i in self.objects],
            "resolved_parameters": self.resolved_parameters,
        }

    @staticmethod
    def from_dict(d: dict) -> "EmbroideryPlan":
        return EmbroideryPlan(
            objects=[PlanItem.from_dict(i) for i in d.get("objects", [])],
            resolved_parameters=d.get("resolved_parameters", {}),
        )
