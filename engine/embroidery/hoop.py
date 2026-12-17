"""HoopValidator: o bordado cabe no bastidor escolhido? Nunca redimensiona sozinho."""
from __future__ import annotations

from dataclasses import dataclass

# margem de seguranca padrao (mm) — configuravel/calibravel depois
MARGEM_PADRAO_MM = 5.0


@dataclass
class HoopResult:
    fits: bool
    pattern_width_mm: float
    pattern_height_mm: float
    hoop_width_mm: float
    hoop_height_mm: float
    margin_mm: float
    overflow_x_mm: float
    overflow_y_mm: float

    def to_dict(self) -> dict:
        return {
            "fits": self.fits,
            "pattern_width_mm": round(self.pattern_width_mm, 2),
            "pattern_height_mm": round(self.pattern_height_mm, 2),
            "hoop_width_mm": self.hoop_width_mm,
            "hoop_height_mm": self.hoop_height_mm,
            "margin_mm": self.margin_mm,
            "overflow_x_mm": round(self.overflow_x_mm, 2),
            "overflow_y_mm": round(self.overflow_y_mm, 2),
        }


def validar_bastidor(
    pattern_width_mm: float,
    pattern_height_mm: float,
    hoop_width_mm: float,
    hoop_height_mm: float,
    margin_mm: float = MARGEM_PADRAO_MM,
) -> HoopResult:
    util_w = hoop_width_mm - 2 * margin_mm
    util_h = hoop_height_mm - 2 * margin_mm
    over_x = max(0.0, pattern_width_mm - util_w)
    over_y = max(0.0, pattern_height_mm - util_h)
    return HoopResult(
        fits=(over_x <= 0 and over_y <= 0),
        pattern_width_mm=pattern_width_mm,
        pattern_height_mm=pattern_height_mm,
        hoop_width_mm=hoop_width_mm,
        hoop_height_mm=hoop_height_mm,
        margin_mm=margin_mm,
        overflow_x_mm=over_x,
        overflow_y_mm=over_y,
    )
