"""Checksum do pattern: se nada relevante mudou, nao recalcular."""
from __future__ import annotations

import hashlib
import json


def pattern_checksum(
    processed_checksum: str,
    width_mm: float,
    height_mm: float,
    fabric: str | None,
    style: str | None,
    preset_version: int | None,
) -> str:
    base = json.dumps(
        {
            "processed": processed_checksum,
            "w": round(float(width_mm), 3),
            "h": round(float(height_mm), 3),
            "fabric": fabric or "",
            "style": style or "",
            "preset_version": preset_version if preset_version is not None else 0,
        },
        sort_keys=True,
    )
    return hashlib.sha256(base.encode("utf-8")).hexdigest()
