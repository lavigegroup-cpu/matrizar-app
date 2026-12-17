"""EmbroideryPattern: representacao interna neutra do bordado (nosso formato).

Os exportadores futuros (DST/PES/JEF) apenas convertem ISTO para formatos externos.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .commands import EmbroideryCommand
from .objects import EmbroideryObject
from .palette import ThreadColor
from .version import (
    COORDINATE_SYSTEM,
    EMBROIDERY_ENGINE_VERSION,
    PATTERN_SCHEMA_VERSION,
)


class SchemaError(ValueError):
    pass


@dataclass
class EmbroideryPattern:
    id: str
    width_mm: float
    height_mm: float
    palette: list[ThreadColor] = field(default_factory=list)
    objects: list[EmbroideryObject] = field(default_factory=list)
    commands: list[EmbroideryCommand] = field(default_factory=list)
    # Fase 9: composicao final na ordem de bordado (usada pelos exportadores futuros).
    # `commands` (acima) permanece como os comandos por objeto na ordem de planejamento.
    global_commands: list[EmbroideryCommand] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    image_engine_version: str = "image-v1"
    embroidery_engine_version: str = EMBROIDERY_ENGINE_VERSION
    schema_version: int = PATTERN_SCHEMA_VERSION

    # ------------------------------------------------------------------ dict
    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "id": self.id,
            "image_engine_version": self.image_engine_version,
            "embroidery_engine_version": self.embroidery_engine_version,
            "coordinate_system": COORDINATE_SYSTEM,
            "width_mm": round(self.width_mm, 4),
            "height_mm": round(self.height_mm, 4),
            "palette": [c.to_dict() for c in self.palette],
            "objects": [o.to_dict() for o in self.objects],
            "commands": [c.to_dict() for c in self.commands],
            "global_commands": [c.to_dict() for c in self.global_commands],
            "metadata": self.metadata,
        }

    @staticmethod
    def from_dict(d: dict) -> "EmbroideryPattern":
        validar_schema(d)
        return EmbroideryPattern(
            id=str(d["id"]),
            width_mm=float(d["width_mm"]),
            height_mm=float(d["height_mm"]),
            palette=[ThreadColor.from_dict(c) for c in d.get("palette", [])],
            objects=[EmbroideryObject.from_dict(o) for o in d.get("objects", [])],
            commands=[EmbroideryCommand.from_dict(c) for c in d.get("commands", [])],
            global_commands=[
                EmbroideryCommand.from_dict(c) for c in d.get("global_commands", [])
            ],
            metadata=d.get("metadata", {}),
            image_engine_version=d.get("image_engine_version", "image-v1"),
            embroidery_engine_version=d.get(
                "embroidery_engine_version", EMBROIDERY_ENGINE_VERSION
            ),
            schema_version=int(d.get("schema_version", PATTERN_SCHEMA_VERSION)),
        )


def validar_schema(d: dict) -> None:
    """Nunca confia que um JSON antigo tenha o schema atual."""
    if not isinstance(d, dict):
        raise SchemaError("pattern_nao_e_objeto")
    sv = d.get("schema_version")
    if sv is None:
        raise SchemaError("schema_version_ausente")
    if int(sv) > PATTERN_SCHEMA_VERSION:
        raise SchemaError(f"schema_version_futuro:{sv}")
    for campo in ("id", "width_mm", "height_mm", "objects", "commands"):
        if campo not in d:
            raise SchemaError(f"campo_obrigatorio_ausente:{campo}")
    if not isinstance(d["objects"], list) or not isinstance(d["commands"], list):
        raise SchemaError("objects_ou_commands_nao_e_lista")
