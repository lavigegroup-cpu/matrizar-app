"""Gera o Kit de Calibracao: build_pattern + export para cada geometria tecnica.

NAO altera nenhum preset. Apenas roda o motor com os presets ATUAIS (baseline) e
empacota manifest + arquivos de maquina + previews + ficha de avaliacao.
"""
from __future__ import annotations

import hashlib

from ..build import build_pattern
from ..pattern import EmbroideryPattern
from ..version import (
    CALIBRATION_VERSION,
    EMBROIDERY_ENGINE_VERSION,
    EXPORTER_DST_VERSION,
    EXPORTER_JEF_VERSION,
    EXPORTER_PES_VERSION,
)
from ..export import DSTExporter, DSTExportSettings
from ..export import JEFExporter, JEFExportSettings
from ..export import PESExporter, PESExportSettings
from .geometries import kit_v1_samples

_EXPORTERS = {
    "dst": (DSTExporter, DSTExportSettings, EXPORTER_DST_VERSION),
    "pes": (PESExporter, PESExportSettings, EXPORTER_PES_VERSION),
    "jef": (JEFExporter, JEFExportSettings, EXPORTER_JEF_VERSION),
}


def gerar_kit(
    *,
    fabric: str,
    machine: dict,
    formato: str,
    thread: str = "poliester 40wt",
    needle: str = "75/11",
    stabilizer: str = "destacavel medio",
    fabric_preset: dict | None = None,
    preset_version: int | None = None,
) -> dict:
    """Retorna dict com manifest, samples (com bytes b64) e ficha_html."""
    fmt = formato.lower()
    if fmt not in _EXPORTERS:
        raise ValueError(f"formato_nao_suportado:{formato}")
    Exporter, Settings, exporter_version = _EXPORTERS[fmt]

    samples_out: list[dict] = []
    manifest_samples: list[dict] = []

    for g in kit_v1_samples():
        art = g["artwork"]
        w_mm, h_mm = g["width_mm"], g["height_mm"]
        built = build_pattern(
            art, w_mm, h_mm,
            fabric=fabric, style="automatico",
            fabric_preset=fabric_preset, preset_version=preset_version,
            processed_checksum=f"calib-{g['test_id']}-{fabric}",
        )
        pat = EmbroideryPattern.from_dict(built["pattern"])
        try:
            exp = Exporter().export(pat, Settings(design_name=f"CAL {g['test_id']}",
                                                  strict_validation=False))
        except Exception as e:  # noqa: BLE001 — geometria no limite pode nao gerar pontos
            exp = _ExportFalhou(str(e)[:120])

        md = built["metrics"]
        params_snapshot = {
            "resolved_parameters": md.get("resolved_parameters"),
            "fabric_type": md.get("fabric_type"),
            "fabric_preset_version": md.get("fabric_preset_version"),
            "pull_compensation_by_object": [
                o.get("pull_compensation_mm") for o in md.get("objects_debug", [])
            ],
            "underlay_by_object": [
                o.get("underlay_strategy") for o in md.get("objects_debug", [])
            ],
        }
        entrada = {
            "test_id": g["test_id"],
            "label": g["label"],
            "group": g["group"],
            "stitch_type": g["stitch_type"],
            "planned_width_mm": round(md.get("simulation_metrics", {})
                                     .get("bounds_mm", [0, 0, w_mm, h_mm])[2], 2),
            "planned_height_mm": round(md.get("simulation_metrics", {})
                                       .get("bounds_mm", [0, 0, w_mm, h_mm])[3], 2),
            "pattern_id": built["pattern"]["id"],
            "pattern_checksum": built["checksum"],
            "sequence_checksum": md.get("sequence_checksum"),
            "simulation_checksum": md.get("simulation_checksum"),
            "export_checksum": exp.export_checksum,
            "export_ok": exp.ok,
            "export_warnings": exp.warnings,
            "export_errors": exp.errors,
            "stitch_count": md.get("total_stitch_count"),
            "estimated_seconds": md.get("estimated_machine_time_seconds"),
            "fabric": fabric,
            "format": fmt,
            "thread": thread,
            "needle": needle,
            "stabilizer": stabilizer,
            "machine": machine,
            "settings_snapshot": params_snapshot,
            "preset_version": md.get("fabric_preset_version"),
            "engine_version": EMBROIDERY_ENGINE_VERSION,
            "exporter_version": exporter_version,
            "calibration_version": CALIBRATION_VERSION,
            "filename": exp.filename or f"cal-{g['test_id']}.{fmt}",
            "observe": g["observe"],
        }
        manifest_samples.append(entrada)
        samples_out.append({
            **entrada,
            "file_bytes_base64": _b64(exp.bytes) if exp.bytes else "",
            "final_preview_png_base64": built.get("final_preview_png_base64", ""),
            "tech_preview_global_png_base64": built.get("tech_preview_global_png_base64", ""),
        })

    manifest = {
        "calibration_version": CALIBRATION_VERSION,
        "engine_version": EMBROIDERY_ENGINE_VERSION,
        "exporter_version": exporter_version,
        "fabric": fabric,
        "format": fmt,
        "thread": thread,
        "needle": needle,
        "stabilizer": stabilizer,
        "machine": machine,
        "physical_validation_pending": True,
        "sample_count": len(manifest_samples),
        "samples": manifest_samples,
        "checksum": hashlib.sha256(
            "|".join(s["export_checksum"] for s in manifest_samples).encode()
        ).hexdigest(),
    }
    from .ficha import montar_ficha_html

    return {
        "manifest": manifest,
        "samples": samples_out,
        "ficha_html": montar_ficha_html(manifest, manifest_samples),
    }


class _ExportFalhou:
    """Placeholder quando a geometria de teste (deliberadamente no limite) nao exporta."""

    def __init__(self, motivo: str) -> None:
        self.bytes = b""
        self.filename = ""
        self.ok = False
        self.export_checksum = ""
        self.warnings: list[str] = []
        self.errors = ["CALIBRATION_SAMPLE_NOT_EXPORTABLE", motivo]


def _b64(b: bytes) -> str:
    import base64

    return base64.b64encode(b).decode()
