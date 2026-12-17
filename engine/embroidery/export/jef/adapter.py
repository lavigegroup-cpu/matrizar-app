"""JEF adapter: NormCmd stream -> stream absoluto em unidades JEF. Reusa common."""
from __future__ import annotations

from ..common.format_adapter import adaptar_formato
from .constants import JEF_MAX_DELTA, JEF_UNIT_MM


def adaptar_jef(norm, *, center_design: bool = True, trim_strategy: str = "omit"):
    return adaptar_formato(
        norm, unit_mm=JEF_UNIT_MM, max_delta=JEF_MAX_DELTA, flip_y=True,
        center_design=center_design, trim_strategy=trim_strategy, prefix="JEF",
    )
