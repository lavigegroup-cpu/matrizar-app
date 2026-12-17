"""Tipos comuns aos exportadores (Fase 11). Arquitetura pronta para pes/ e jef/ depois."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ExportResult:
    format: str
    filename: str
    bytes: bytes
    byte_length: int
    exporter_version: str
    source_pattern_checksum: str
    export_checksum: str
    stitch_count: int = 0
    jump_count: int = 0
    color_change_count: int = 0
    trim_count: int = 0
    bounds_mm: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0, 0.0])
    max_quantization_error_mm: float = 0.0
    mean_quantization_error_mm: float = 0.0
    max_export_deviation_mm: float = 0.0
    mean_export_deviation_mm: float = 0.0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    validation: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self, include_bytes: bool = False) -> dict:
        d = {
            "format": self.format,
            "filename": self.filename,
            "byte_length": self.byte_length,
            "exporter_version": self.exporter_version,
            "source_pattern_checksum": self.source_pattern_checksum,
            "export_checksum": self.export_checksum,
            "stitch_count": self.stitch_count,
            "jump_count": self.jump_count,
            "color_change_count": self.color_change_count,
            "trim_count": self.trim_count,
            "bounds_mm": [round(v, 3) for v in self.bounds_mm],
            "max_quantization_error_mm": round(self.max_quantization_error_mm, 4),
            "mean_quantization_error_mm": round(self.mean_quantization_error_mm, 4),
            "max_export_deviation_mm": round(self.max_export_deviation_mm, 4),
            "mean_export_deviation_mm": round(self.mean_export_deviation_mm, 4),
            "warnings": sorted(set(self.warnings)),
            "errors": sorted(set(self.errors)),
            "validation": self.validation,
            "metadata": self.metadata,
            "ok": self.ok,
        }
        if include_bytes:
            import base64

            d["bytes_base64"] = base64.b64encode(self.bytes).decode()
        return d


class EmbroideryExporter:
    """Interface comum. DSTExporter implementa; PES/JEF virao na Fase 12."""

    format = "abstract"

    def validate(self, pattern) -> tuple[list[str], list[str]]:  # (errors, warnings)
        raise NotImplementedError

    def export(self, pattern, settings=None) -> ExportResult:
        raise NotImplementedError
