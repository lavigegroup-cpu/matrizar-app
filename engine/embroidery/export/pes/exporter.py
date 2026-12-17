"""PESExporter: EmbroideryPattern -> ExportResult (.pes) com roundtrip e validacao."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from ...version import EXPORTER_PES_VERSION
from ..common.normalize import bounds_mm, normalizar
from ..common.pyemb_bridge import deviation as _dev
from ..common.types import EmbroideryExporter, ExportResult
from ..dst.header import sanitizar_nome
from .adapter import adaptar_pes
from .constants import PES_UNIT_MM, PES_VERSION
from .metrics import analisar_cores_pes
from .reader import ler_pes
from .validation import PESPreExportValidator, validar_pos_export_pes
from .writer import escrever_pes


@dataclass
class PESExportSettings:
    design_name: str = "MATRIZ"
    version: str = PES_VERSION
    center_design: bool = True
    strict_validation: bool = True
    preserve_thread_colors: bool = True


def _filename(nome: str, w_mm: float, h_mm: float) -> str:
    base = "".join(c if c.isalnum() else "-" for c in (nome or "matriz").lower()).strip("-")
    while "--" in base:
        base = base.replace("--", "-")
    return f"{base or 'matriz'}-{round(w_mm)}x{round(h_mm)}.pes"


class PESExporter(EmbroideryExporter):
    format = "pes"

    def __init__(self) -> None:
        self._pre = PESPreExportValidator()

    def validate(self, pattern):
        return self._pre.validate(pattern)

    def export(self, pattern, settings: PESExportSettings | None = None) -> ExportResult:
        settings = settings or PESExportSettings()
        md = pattern.metadata or {}
        src_chk = md.get("sequence_checksum") or md.get("simulation_checksum") or ""
        pal_hex = [c.to_dict().get("hex", "#000000") if hasattr(c, "to_dict")
                   else getattr(c, "hex", "#000000") for c in pattern.palette]

        pre_err, pre_warn = self.validate(pattern)
        if pre_err and settings.strict_validation:
            return ExportResult(
                format="pes", filename="", bytes=b"", byte_length=0,
                exporter_version=EXPORTER_PES_VERSION, source_pattern_checksum=src_chk,
                export_checksum="", warnings=pre_warn,
                errors=pre_err + ["PES_EXPORT_FAILED"],
                validation={"pre": {"errors": pre_err, "warnings": pre_warn}},
            )

        norm, nerr = normalizar(pattern.global_commands)
        b_mm = bounds_mm(norm)
        stream = adaptar_pes(
            norm, center_design=settings.center_design,
            trim_strategy="omit",
        )
        if stream.counts.get("stitch", 0) < 1:
            return ExportResult(
                format="pes", filename="", bytes=b"", byte_length=0,
                exporter_version=EXPORTER_PES_VERSION, source_pattern_checksum=src_chk,
                export_checksum="", warnings=sorted(set(pre_warn + stream.warnings)),
                errors=["NO_STITCHES_TO_EXPORT", "PES_EXPORT_FAILED"],
                validation={"pre": {"errors": pre_err, "warnings": pre_warn}},
            )
        raw = escrever_pes(stream.items, pal_hex)
        readback = ler_pes(raw)
        dev = _dev(stream, readback, PES_UNIT_MM)
        cores = analisar_cores_pes(pal_hex, readback["threads_rgb"])

        pos_err, pos_warn = validar_pos_export_pes(
            raw, readback, esperado_stitch=stream.counts["stitch"],
            esperado_color_change=stream.counts["color_change"],
            bounds_esperado_mm=b_mm, deviation=dev, unit_mm=PES_UNIT_MM,
        )
        if cores["max_color_distance"] > 60:
            pos_warn.append("PES_COLOR_MISMATCH")

        warnings = sorted(set(pre_warn + pos_warn + stream.warnings))
        errors = sorted(set(pos_err))
        if errors:
            errors = sorted(set(errors + ["PES_EXPORT_FAILED"]))

        export_chk = hashlib.sha256("|".join([
            src_chk, EXPORTER_PES_VERSION, settings.version,
            sanitizar_nome(settings.design_name), str(settings.center_design),
        ]).encode()).hexdigest()

        return ExportResult(
            format="pes",
            filename=_filename(settings.design_name, pattern.width_mm, pattern.height_mm),
            bytes=raw, byte_length=len(raw),
            exporter_version=EXPORTER_PES_VERSION, source_pattern_checksum=src_chk,
            export_checksum=export_chk,
            stitch_count=readback["stitch_count"], jump_count=readback["jump_count"],
            color_change_count=readback["color_change_count"], trim_count=stream.trim_count,
            bounds_mm=[v * PES_UNIT_MM for v in readback["bounds_units"]],
            max_quantization_error_mm=stream.max_quantization_error_mm,
            mean_quantization_error_mm=stream.mean_quantization_error_mm,
            max_export_deviation_mm=dev["max_mm"], mean_export_deviation_mm=dev["mean_mm"],
            warnings=warnings, errors=errors,
            validation={
                "pre": {"errors": pre_err, "warnings": pre_warn},
                "post": {"errors": pos_err, "warnings": pos_warn},
                "roundtrip": dev, "colors": cores,
                "movement_splits": stream.movement_splits,
            },
            metadata={
                "design_name": sanitizar_nome(settings.design_name),
                "pes_version": settings.version,
                "unit_mm": PES_UNIT_MM,
                "source_bounds_mm": [round(v, 3) for v in b_mm],
            },
        )
