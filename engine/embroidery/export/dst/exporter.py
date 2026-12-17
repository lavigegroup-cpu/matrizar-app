"""DSTExporter: EmbroideryPattern -> ExportResult (.dst) com roundtrip e validacao."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from ...version import EXPORTER_DST_VERSION
from ..common.normalize import bounds_mm, normalizar
from ..common.types import EmbroideryExporter, ExportResult
from .commands import adaptar
from .constants import DEFAULT_TRIM_STRATEGY
from .decoder import decodificar_para_mm
from .encoder import escrever_dst
from .header import checar_header, sanitizar_nome
from .metrics import desvio_roundtrip
from .reader import parse_header
from .validation import DSTPreExportValidator, validar_pos_export


@dataclass
class DSTExportSettings:
    design_name: str = "MATRIZ"
    center_design: bool = True
    encode_trim_strategy: str = DEFAULT_TRIM_STRATEGY
    strict_validation: bool = True


def _filename(nome: str, w_mm: float, h_mm: float) -> str:
    base = (nome or "matriz").lower()
    base = "".join(c if c.isalnum() else "-" for c in base).strip("-") or "matriz"
    while "--" in base:
        base = base.replace("--", "-")
    return f"{base}-{round(w_mm)}x{round(h_mm)}.dst"


class DSTExporter(EmbroideryExporter):
    format = "dst"

    def __init__(self) -> None:
        self._pre = DSTPreExportValidator()

    def validate(self, pattern):
        return self._pre.validate(pattern)

    def export(self, pattern, settings: DSTExportSettings | None = None) -> ExportResult:
        settings = settings or DSTExportSettings()
        md = pattern.metadata or {}
        src_chk = md.get("sequence_checksum") or md.get("simulation_checksum") or ""

        pre_err, pre_warn = self.validate(pattern)
        if pre_err and settings.strict_validation:
            return ExportResult(
                format="dst", filename="", bytes=b"", byte_length=0,
                exporter_version=EXPORTER_DST_VERSION, source_pattern_checksum=src_chk,
                export_checksum="", warnings=pre_warn, errors=pre_err + ["DST_EXPORT_FAILED"],
                validation={"pre": {"errors": pre_err, "warnings": pre_warn}},
            )

        norm, nerr = normalizar(pattern.global_commands)
        b_mm = bounds_mm(norm)
        adapt = adaptar(
            norm, center_design=settings.center_design,
            trim_strategy=settings.encode_trim_strategy,
        )
        if adapt.counts.get("stitch", 0) < 1:
            return ExportResult(
                format="dst", filename="", bytes=b"", byte_length=0,
                exporter_version=EXPORTER_DST_VERSION, source_pattern_checksum=src_chk,
                export_checksum="", warnings=sorted(set(pre_warn)),
                errors=["NO_STITCHES_TO_EXPORT", "DST_EXPORT_FAILED"],
                validation={"pre": {"errors": pre_err, "warnings": pre_warn}},
            )

        design = sanitizar_nome(settings.design_name)
        raw = escrever_dst(adapt.items, design)

        decoded = decodificar_para_mm(raw, adapt.transform)
        dev = desvio_roundtrip(norm, decoded["points_mm"])

        hdr = parse_header(raw)
        hdr_problemas = checar_header(
            hdr, record_count=decoded["stitch_count"] + decoded["jump_count"],
            color_changes=adapt.counts["color_change"],
        )

        pos_err, pos_warn = validar_pos_export(
            raw, decoded,
            esperado_stitch=adapt.counts["stitch"],
            esperado_jump=adapt.counts["jump"],
            esperado_color_change=adapt.counts["color_change"],
            bounds_esperado_mm=b_mm,
            deviation=dev,
        )
        pos_err += hdr_problemas

        warnings = sorted(set(pre_warn + pos_warn + adapt.warnings + nerr))
        errors = sorted(set(pos_err + ([] if not nerr else [])))
        if errors:
            errors = sorted(set(errors + ["DST_EXPORT_FAILED"]))

        export_chk = hashlib.sha256(
            "|".join([
                src_chk, EXPORTER_DST_VERSION, design,
                str(settings.center_design), settings.encode_trim_strategy,
            ]).encode("utf-8")
        ).hexdigest()

        return ExportResult(
            format="dst",
            filename=_filename(settings.design_name, pattern.width_mm, pattern.height_mm),
            bytes=raw,
            byte_length=len(raw),
            exporter_version=EXPORTER_DST_VERSION,
            source_pattern_checksum=src_chk,
            export_checksum=export_chk,
            stitch_count=decoded["stitch_count"],
            jump_count=decoded["jump_count"],
            color_change_count=decoded["color_change_count"],
            trim_count=adapt.trim_count,
            bounds_mm=decoded["bounds_mm"],
            max_quantization_error_mm=adapt.max_quantization_error_mm,
            mean_quantization_error_mm=adapt.mean_quantization_error_mm,
            max_export_deviation_mm=dev["max_mm"],
            mean_export_deviation_mm=dev["mean_mm"],
            warnings=warnings,
            errors=errors,
            validation={
                "pre": {"errors": pre_err, "warnings": pre_warn},
                "post": {"errors": pos_err, "warnings": pos_warn},
                "header": hdr,
                "roundtrip": dev,
                "movement_splits": adapt.movement_splits,
            },
            metadata={
                "design_name": design,
                "transform": adapt.transform.to_dict(),
                "trim_strategy": settings.encode_trim_strategy,
                "source_bounds_mm": [round(v, 3) for v in b_mm],
                "record_count": decoded["record_count"],
            },
        )
