"""Paleta interna de linhas. Sem mapeamento para catalogos comerciais ainda."""
from __future__ import annotations

from dataclasses import dataclass


def _rgb_de_hex(hexcor: str) -> tuple[int, int, int]:
    h = hexcor.lstrip("#")
    if len(h) != 6:
        return (0, 0, 0)
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


@dataclass
class ThreadColor:
    id: int
    rgb: tuple[int, int, int]
    hex: str
    source_color: str
    order: int

    @staticmethod
    def from_hex(idx: int, hexcor: str) -> "ThreadColor":
        h = hexcor if hexcor.startswith("#") else f"#{hexcor}"
        return ThreadColor(
            id=idx, rgb=_rgb_de_hex(h), hex=h.lower(), source_color=h.lower(), order=idx
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "rgb": list(self.rgb),
            "hex": self.hex,
            "source_color": self.source_color,
            "order": self.order,
        }

    @staticmethod
    def from_dict(d: dict) -> "ThreadColor":
        return ThreadColor(
            id=int(d["id"]),
            rgb=tuple(d["rgb"]),  # type: ignore[arg-type]
            hex=d["hex"],
            source_color=d.get("source_color", d["hex"]),
            order=int(d.get("order", d["id"])),
        )


def construir_paleta(hexes: list[str]) -> list[ThreadColor]:
    return [ThreadColor.from_hex(i, h) for i, h in enumerate(hexes)]
