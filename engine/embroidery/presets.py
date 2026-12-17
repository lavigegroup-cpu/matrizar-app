"""PresetResolver: (fabric, art_type, style, geometry) -> ResolvedParameters.

Valores default centralizados e documentados aqui. Alguns ainda nao sao usados
nesta fase (density, underlay, pull_compensation) — o contrato precisa existir
para as Fases 5-9. Serao calibrados com testes fisicos depois.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .fabric import FabricResolvedSettings, resolver_tecido

# ---------------------------------------------------------------------------
# Defaults conservadores. NAO sao valores finais — precisam de calibracao real.
# ---------------------------------------------------------------------------
# NOTA: defaults de running NAO calibrados fisicamente (UNVERIFIED_DEFAULTS).
DEFAULTS = {
    "running_target_length_mm": 2.2,
    "running_min_length_mm": 0.8,
    "running_max_length_mm": 4.0,
    "corner_angle_threshold_deg": 35.0,
    "sharp_corner_threshold_deg": 150.0,
    "curve_adaptation_enabled": True,
    "curve_gain": 0.6,
    "min_curve_target_frac": 0.45,
    "max_curve_deviation_mm": 0.4,
    "closed_path_seam_strategy": "low_curvature",
    "epsilon_mm": 0.05,
    "min_feature_mm": 1.0,
    "line_max_width_mm": 1.4,
    "narrow_max_width_mm": 6.0,
    "contour_complexity_limit": 0.9,
    "preferred_strategy": "auto",
    "density_mm": 0.42,          # = espacamento entre carreiras do tatami (ver fill/spacing.py)
    "underlay": "auto",          # (Fase 9+)
    "pull_compensation_mm": 0.2, # (Fase 8+)
    "max_stitch_length_mm": 7.0,
    "min_stitch_length_mm": 0.5,
    # ---- FILL / TATAMI (Fase 6) — UNVERIFIED_DEFAULTS ----
    "fill_row_spacing_mm": 0.42,
    "fill_target_length_mm": 3.0,
    "fill_min_length_mm": 1.0,
    "fill_max_length_mm": 4.5,
    "fill_angle_deg": 0.0,
    "fill_angle_mode": "fixed",
    "fill_alternate_rows": True,
    "fill_stagger_enabled": True,
    "fill_stagger_fraction": 0.5,
    "fill_travel_strategy": "edge_connect_if_safe",
    "fill_max_internal_travel_mm": 8.0,
    "fill_min_region_mm2": 9.0,
    "fill_min_width_mm": 1.8,
    "fill_max_stitches_per_object": 40000,
    # ---- SATIN (Fase 7) — UNVERIFIED_DEFAULTS ----
    "satin_spacing_mm": 0.4,
    "satin_min_spacing_mm": 0.2,
    "satin_max_spacing_mm": 0.8,
    "satin_min_width_mm": 1.0,
    "satin_preferred_max_width_mm": 6.0,
    "satin_hard_max_width_mm": 9.0,
    "satin_curve_gain": 0.9,
    "satin_split_enabled": True,
    "satin_split_threshold_mm": 5.0,
    "satin_split_stitch_length_mm": 4.0,
    "satin_max_stitch_length_mm": 7.0,
    "satin_max_stitches_per_object": 20000,
}

# ajuste leve por estilo (running + fill)
_POR_ESTILO = {
    "minimalista": {
        "running_target_length_mm": 2.8, "min_feature_mm": 1.4,
        "fill_row_spacing_mm": 0.55, "fill_target_length_mm": 3.4,
        "satin_spacing_mm": 0.5,
    },
    "contorno": {"running_target_length_mm": 2.4, "min_feature_mm": 1.2},
    "tradicional": {
        "running_target_length_mm": 2.0,
        "fill_row_spacing_mm": 0.38, "fill_target_length_mm": 2.8,
        "satin_spacing_mm": 0.35,
    },
    "aplique": {"running_target_length_mm": 2.4},
    "automatico": {},
}


@dataclass
class ResolvedParameters:
    running_target_length_mm: float
    running_min_length_mm: float
    running_max_length_mm: float
    corner_angle_threshold_deg: float
    sharp_corner_threshold_deg: float
    curve_adaptation_enabled: bool
    curve_gain: float
    min_curve_target_frac: float
    max_curve_deviation_mm: float
    closed_path_seam_strategy: str
    epsilon_mm: float
    min_feature_mm: float
    line_max_width_mm: float
    narrow_max_width_mm: float
    contour_complexity_limit: float
    preferred_strategy: str
    density_mm: float
    underlay: str
    pull_compensation_mm: float
    max_stitch_length_mm: float
    min_stitch_length_mm: float
    fill_row_spacing_mm: float
    fill_target_length_mm: float
    fill_min_length_mm: float
    fill_max_length_mm: float
    fill_angle_deg: float
    fill_angle_mode: str
    fill_alternate_rows: bool
    fill_stagger_enabled: bool
    fill_stagger_fraction: float
    fill_travel_strategy: str
    fill_max_internal_travel_mm: float
    fill_min_region_mm2: float
    fill_min_width_mm: float
    fill_max_stitches_per_object: int
    satin_spacing_mm: float
    satin_min_spacing_mm: float
    satin_max_spacing_mm: float
    satin_min_width_mm: float
    satin_preferred_max_width_mm: float
    satin_hard_max_width_mm: float
    satin_curve_gain: float
    satin_split_enabled: bool
    satin_split_threshold_mm: float
    satin_split_stitch_length_mm: float
    satin_max_stitch_length_mm: float
    satin_max_stitches_per_object: int
    fabric: FabricResolvedSettings | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    # ---- Fase 8: underlay + compensacao por tipo de ponto ----
    def _fabric(self) -> FabricResolvedSettings:
        return self.fabric or resolver_tecido(None, None, None)

    def to_underlay_settings(self, kind: str):
        from .underlay import UnderlaySettings

        fab = self._fabric()
        if kind == "satin":
            strategies = fab.satin_underlay
        elif kind == "fill":
            strategies = fab.fill_underlay
        else:
            strategies = fab.running_underlay
        return UnderlaySettings(
            strategies=list(strategies),
            stitch_length_mm=fab.underlay_stitch_length_mm,
            inset_mm=fab.underlay_inset_mm,
            zigzag_spacing_mm=fab.underlay_spacing_mm,
            fill_row_spacing_mm=max(1.2, fab.underlay_spacing_mm * 1.6),
            max_stitch_length_mm=self.max_stitch_length_mm,
            epsilon_mm=self.epsilon_mm,
        )

    def to_compensation_settings(self, kind: str):
        from .compensation import CompensationSettings

        fab = self._fabric()
        pc = 0.0 if kind == "running" else fab.pull_compensation_mm
        return CompensationSettings(
            pull_compensation_mm=pc,
            epsilon_mm=self.epsilon_mm,
        )

    def to_satin_settings(self):
        from .satin import SatinSettings

        return SatinSettings(
            spacing_mm=self.satin_spacing_mm,
            min_spacing_mm=self.satin_min_spacing_mm,
            max_spacing_mm=self.satin_max_spacing_mm,
            min_width_mm=self.satin_min_width_mm,
            preferred_max_width_mm=self.satin_preferred_max_width_mm,
            hard_max_width_mm=self.satin_hard_max_width_mm,
            curve_gain=self.satin_curve_gain,
            split_enabled=bool(self.satin_split_enabled),
            split_threshold_mm=self.satin_split_threshold_mm,
            split_stitch_length_mm=self.satin_split_stitch_length_mm,
            max_stitch_length_mm=self.satin_max_stitch_length_mm,
            min_stitch_length_mm=self.min_stitch_length_mm,
            epsilon_mm=self.epsilon_mm,
            max_stitches_per_object=int(self.satin_max_stitches_per_object),
        )

    def to_fill_settings(self):
        from .fill import AngleMode, FillSettings, TravelStrategy

        return FillSettings(
            row_spacing_mm=self.fill_row_spacing_mm,
            target_stitch_length_mm=self.fill_target_length_mm,
            min_stitch_length_mm=self.fill_min_length_mm,
            max_stitch_length_mm=self.fill_max_length_mm,
            angle_deg=self.fill_angle_deg,
            angle_mode=AngleMode(self.fill_angle_mode),
            alternate_rows=bool(self.fill_alternate_rows),
            stagger_enabled=bool(self.fill_stagger_enabled),
            stagger_fraction=self.fill_stagger_fraction,
            travel_strategy=TravelStrategy(self.fill_travel_strategy),
            max_internal_travel_mm=self.fill_max_internal_travel_mm,
            epsilon_mm=self.epsilon_mm,
            min_region_mm2=self.fill_min_region_mm2,
            min_width_mm=self.fill_min_width_mm,
            max_stitches_per_object=int(self.fill_max_stitches_per_object),
        )

    def to_running_settings(self):
        from .running import RunningSettings, SeamStrategy

        return RunningSettings(
            target_stitch_length_mm=self.running_target_length_mm,
            min_stitch_length_mm=self.running_min_length_mm,
            max_stitch_length_mm=self.running_max_length_mm,
            corner_angle_threshold_deg=self.corner_angle_threshold_deg,
            sharp_corner_threshold_deg=self.sharp_corner_threshold_deg,
            curve_adaptation_enabled=bool(self.curve_adaptation_enabled),
            curve_gain=self.curve_gain,
            min_curve_target_frac=self.min_curve_target_frac,
            max_curve_deviation_mm=self.max_curve_deviation_mm,
            closed_path_seam_strategy=SeamStrategy(self.closed_path_seam_strategy),
            epsilon_mm=self.epsilon_mm,
        )


class PresetResolver:
    """Combina defaults + presets vindos do banco (opcionais) + ajuste por estilo."""

    def __init__(
        self,
        fabric_preset: dict | None = None,
        digitizing_preset: dict | None = None,
        preset_version: int | None = None,
    ) -> None:
        self.fabric_preset = fabric_preset or {}
        self.digitizing_preset = digitizing_preset or {}
        self.preset_version = preset_version

    def resolve(
        self,
        fabric: str | None,
        art_type: str | None,
        style: str | None,
    ) -> ResolvedParameters:
        v = dict(DEFAULTS)
        v.update(_POR_ESTILO.get((style or "automatico"), {}))

        fp = self.fabric_preset
        if fp.get("min_feature_mm") is not None:
            v["min_feature_mm"] = float(fp["min_feature_mm"])
        if fp.get("max_stitch_mm") is not None:
            v["max_stitch_length_mm"] = float(fp["max_stitch_mm"])
        if fp.get("min_stitch_mm") is not None:
            v["min_stitch_length_mm"] = float(fp["min_stitch_mm"])
        if fp.get("density_min") is not None and fp.get("density_max") is not None:
            v["density_mm"] = (float(fp["density_min"]) + float(fp["density_max"])) / 2.0
            # densidade do tecido = espacamento entre carreiras do fill / penetracoes do satin
            v["fill_row_spacing_mm"] = v["density_mm"]
            v["satin_spacing_mm"] = max(0.2, min(0.8, v["density_mm"] * 0.9))
        if fp.get("pull_compensation_mm") is not None:
            v["pull_compensation_mm"] = float(fp["pull_compensation_mm"])
        if fp.get("underlay_type"):
            v["underlay"] = str(fp["underlay_type"])

        fab = resolver_tecido(fabric, self.fabric_preset or None, self.preset_version)
        # densidade do tecido afeta espacamento das carreiras / penetracoes
        df = fab.density_factor
        if abs(df - 1.0) > 1e-6:
            v["fill_row_spacing_mm"] = round(v["fill_row_spacing_mm"] * df, 4)
            v["satin_spacing_mm"] = round(
                max(0.2, min(0.8, v["satin_spacing_mm"] * df)), 4
            )
            v["density_mm"] = round(v["density_mm"] * df, 4)
        v["pull_compensation_mm"] = fab.pull_compensation_mm
        v["min_feature_mm"] = max(v["min_feature_mm"], fab.min_feature_mm)

        dp = self.digitizing_preset.get("parameters", {}) if self.digitizing_preset else {}
        for k in list(v.keys()):
            if k in dp:
                v[k] = dp[k]

        return ResolvedParameters(fabric=fab, **v)
