"""PES adapter: NormCmd stream -> stream absoluto em unidades PES. Reusa common."""
from __future__ import annotations

from ..common.format_adapter import adaptar_formato
from .constants import PES_MAX_DELTA, PES_UNIT_MM


def adaptar_pes(norm, *, center_design: bool = True, trim_strategy: str = "omit"):
    return adaptar_formato(
        norm, unit_mm=PES_UNIT_MM, max_delta=PES_MAX_DELTA, flip_y=True,
        center_design=center_design, trim_strategy=trim_strategy, prefix="PES",
    )
