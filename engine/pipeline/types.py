"""Representacao intermediaria da arte processada (antes de qualquer ponto de bordado)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Complexidade = Literal["simple", "medium", "complex", "photo_like"]
PapelSugerido = Literal["line", "narrow_region", "filled_region", "unknown"]
NivelSimplificacao = Literal["leve", "recomendada", "forte"]


@dataclass
class Regiao:
    id: int
    color: str  # hex "#rrggbb"
    area: int  # px
    bounding_box: tuple[int, int, int, int]  # x, y, w, h
    holes: int
    complexity: float  # 0..1 (perimetro^2 / area normalizado)
    polygon: list[list[float]]  # contorno externo simplificado [[x, y], ...]
    hole_polygons: list[list[list[float]]]  # contornos dos buracos (px)
    suggested_role: PapelSugerido = "unknown"


@dataclass
class ProcessedArtwork:
    width: int
    height: int
    palette: list[str]
    regions: list[Regiao] = field(default_factory=list)
    complexity: Complexidade = "simple"
    background_removed: bool = False
    simplification_level: NivelSimplificacao = "recomendada"

    def to_dict(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "palette": self.palette,
            "complexity": self.complexity,
            "background_removed": self.background_removed,
            "simplification_level": self.simplification_level,
            "regions": [
                {
                    "id": r.id,
                    "color": r.color,
                    "area": r.area,
                    "bounding_box": list(r.bounding_box),
                    "holes": r.holes,
                    "complexity": round(r.complexity, 4),
                    "polygon": r.polygon,
                    "holes": r.hole_polygons,
                    "suggested_role": r.suggested_role,
                }
                for r in self.regions
            ],
        }


@dataclass
class AnaliseImagem:
    original_width: int
    original_height: int
    aspect_ratio: float
    detected_colors: int
    has_transparency: bool
    contrast: float  # desvio padrao da luminancia, 0..1
    complexity_score: float  # 0..1
    has_background: bool
    small_regions_estimate: int
    edge_density: float  # 0..1

    def to_dict(self) -> dict:
        return {
            "original_width": self.original_width,
            "original_height": self.original_height,
            "aspect_ratio": round(self.aspect_ratio, 4),
            "detected_colors": self.detected_colors,
            "has_transparency": self.has_transparency,
            "contrast": round(self.contrast, 4),
            "complexity_score": round(self.complexity_score, 4),
            "has_background": self.has_background,
            "small_regions_estimate": self.small_regions_estimate,
            "edge_density": round(self.edge_density, 4),
        }
