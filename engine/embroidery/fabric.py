"""Presets por tecido (Fase 8). Valores conservadores e NAO calibrados fisicamente.

Cada tecido define categorias fisicas (estabilidade/elasticidade/textura/espessura),
um fator de densidade, a compensacao de tracao e as estrategias de underlay por tipo
de ponto. Tudo aqui e UNVERIFIED_DEFAULTS — a calibracao real e a Fase 13.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

FABRIC_PRESET_PHYSICAL_STATUS = "UNVERIFIED"
FABRIC_DEFAULT_PRESET_VERSION = 1

# baseline = algodao estavel
_BASELINE = {
    "fabric_type": "algodao",
    "stability": "high",
    "stretch": "none",
    "surface_texture": "smooth",
    "thickness": "medium",
    "density_factor": 1.0,          # multiplica spacing/row_spacing (>1 = mais espacado)
    "pull_compensation_mm": 0.0,    # algodao = baseline / identidade
    "satin_underlay": ["center_walk"],
    "fill_underlay": [],
    "running_underlay": [],
    "underlay_spacing_mm": 1.8,
    "underlay_inset_mm": 0.6,
    "underlay_stitch_length_mm": 2.5,
    "min_feature_mm": 1.0,
    "warnings": [],
}


def _preset(**over) -> dict:
    d = dict(_BASELINE)
    d.update(over)
    return d


FABRIC_DEFAULTS: dict[str, dict] = {
    "algodao": _preset(),
    "feltro": _preset(
        fabric_type="feltro", stability="high", surface_texture="medium",
        thickness="medium", pull_compensation_mm=0.0,
    ),
    "jeans": _preset(
        fabric_type="jeans", stability="high", thickness="thick",
        density_factor=1.05, pull_compensation_mm=0.1,
        satin_underlay=["center_walk"],
    ),
    "moletom": _preset(
        fabric_type="moletom", stability="medium", stretch="low", thickness="thick",
        surface_texture="medium", density_factor=1.05, pull_compensation_mm=0.2,
        satin_underlay=["center_walk", "edge_walk"], fill_underlay=["light_fill"],
    ),
    "malha": _preset(
        fabric_type="malha", stability="low", stretch="high", thickness="thin",
        density_factor=1.1, pull_compensation_mm=0.3,
        satin_underlay=["center_walk", "zigzag"], fill_underlay=["light_fill"],
        underlay_spacing_mm=1.6,
        warnings=["FABRIC_PRESET_UNVERIFIED"],
    ),
    "toalha": _preset(
        fabric_type="toalha", stability="medium", surface_texture="high",
        thickness="thick", density_factor=0.95, pull_compensation_mm=0.25,
        satin_underlay=["center_walk", "zigzag"], fill_underlay=["light_fill"],
        warnings=["FABRIC_PRESET_UNVERIFIED"],
    ),
    "bone": _preset(
        fabric_type="bone", stability="medium", thickness="thick",
        surface_texture="medium", density_factor=1.0, pull_compensation_mm=0.2,
        satin_underlay=["center_walk", "edge_walk"], fill_underlay=["light_fill"],
        warnings=["CAP_PHYSICAL_VALIDATION_REQUIRED", "FABRIC_PRESET_UNVERIFIED"],
    ),
    "delicado": _preset(
        fabric_type="delicado", stability="low", stretch="low", thickness="thin",
        surface_texture="smooth", density_factor=0.9, pull_compensation_mm=0.1,
        satin_underlay=["center_walk"], fill_underlay=[],
        warnings=["FABRIC_PRESET_UNVERIFIED"],
    ),
    "couro": _preset(
        fabric_type="couro", stability="high", thickness="medium",
        surface_texture="smooth", density_factor=1.2, pull_compensation_mm=0.1,
        satin_underlay=[], fill_underlay=[],
        warnings=["FABRIC_PRESET_UNVERIFIED"],
    ),
    "outro": _preset(fabric_type="outro", warnings=["FABRIC_PRESET_UNVERIFIED"]),
}


@dataclass
class FabricResolvedSettings:
    fabric_type: str
    stability: str
    stretch: str
    surface_texture: str
    thickness: str
    density_factor: float
    pull_compensation_mm: float
    satin_underlay: list[str]
    fill_underlay: list[str]
    running_underlay: list[str]
    underlay_spacing_mm: float
    underlay_inset_mm: float
    underlay_stitch_length_mm: float
    min_feature_mm: float
    warnings: list[str] = field(default_factory=list)
    preset_version: int = FABRIC_DEFAULT_PRESET_VERSION
    resolved_from: str = "engine_default"

    def to_dict(self) -> dict:
        return asdict(self)


def resolver_tecido(
    fabric: str | None,
    fabric_preset: dict | None,
    preset_version: int | None,
) -> FabricResolvedSettings:
    slug = (fabric or "outro").lower()
    base = FABRIC_DEFAULTS.get(slug, FABRIC_DEFAULTS["outro"])
    v = dict(base)
    resolved_from = "engine_default"

    if fabric_preset:
        resolved_from = "db_fabric_preset"
        if fabric_preset.get("pull_compensation_mm") is not None:
            v["pull_compensation_mm"] = float(fabric_preset["pull_compensation_mm"])
        if fabric_preset.get("min_feature_mm") is not None:
            v["min_feature_mm"] = float(fabric_preset["min_feature_mm"])
        ut = fabric_preset.get("underlay_type")
        if ut and ut not in ("auto", "none"):
            # o banco guarda uma string; interpretamos como estrategia unica p/ satin
            v = dict(v)
            v["satin_underlay"] = [str(ut)]

    return FabricResolvedSettings(
        fabric_type=v["fabric_type"],
        stability=v["stability"],
        stretch=v["stretch"],
        surface_texture=v["surface_texture"],
        thickness=v["thickness"],
        density_factor=float(v["density_factor"]),
        pull_compensation_mm=float(v["pull_compensation_mm"]),
        satin_underlay=list(v["satin_underlay"]),
        fill_underlay=list(v["fill_underlay"]),
        running_underlay=list(v["running_underlay"]),
        underlay_spacing_mm=float(v["underlay_spacing_mm"]),
        underlay_inset_mm=float(v["underlay_inset_mm"]),
        underlay_stitch_length_mm=float(v["underlay_stitch_length_mm"]),
        min_feature_mm=float(v["min_feature_mm"]),
        warnings=list(v["warnings"]),
        preset_version=int(preset_version) if preset_version is not None else FABRIC_DEFAULT_PRESET_VERSION,
        resolved_from=resolved_from,
    )
