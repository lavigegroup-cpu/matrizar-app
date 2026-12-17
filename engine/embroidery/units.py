"""Conversao deterministica pixel <-> milimetro.

Toda a escala do motor de bordado passa por aqui. Nenhum outro modulo deve
calcular fator de escala por conta propria.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CoordinateTransform:
    """Converte coordenadas da imagem processada (px) para a area fisica (mm).

    Origem (0,0) no canto superior esquerdo nos dois espacos. Escala uniforme
    (mesmo fator em X e Y) para nao distorcer a arte — a altura fisica e derivada
    da proporcao da imagem, salvo quando `height_mm` e imposto.
    """

    pixel_width: int
    pixel_height: int
    width_mm: float
    height_mm: float

    @classmethod
    def from_physical_width(
        cls, pixel_width: int, pixel_height: int, width_mm: float
    ) -> "CoordinateTransform":
        if pixel_width <= 0 or pixel_height <= 0:
            raise ValueError("dimensoes_invalidas")
        if width_mm <= 0:
            raise ValueError("dimensoes_invalidas")
        escala = width_mm / pixel_width
        return cls(pixel_width, pixel_height, float(width_mm), pixel_height * escala)

    @classmethod
    def from_uniform_scale(
        cls, pixel_width: int, pixel_height: int, mm_per_px: float
    ) -> "CoordinateTransform":
        """Escala uniforme explicita (mesmo fator em X e Y). Preferir este caminho:
        a decisao de proporcao ja foi tomada por SizeModel."""
        if pixel_width <= 0 or pixel_height <= 0:
            raise ValueError("dimensoes_invalidas")
        if mm_per_px <= 0:
            raise ValueError("dimensoes_invalidas")
        return cls(
            pixel_width,
            pixel_height,
            pixel_width * float(mm_per_px),
            pixel_height * float(mm_per_px),
        )

    @classmethod
    def from_size_model(cls, sm) -> "CoordinateTransform":
        """Constroi a partir de um embroidery.size_model.SizeModel ja resolvido."""
        pw = int(round(sm.effective_width_mm / sm.scale_x_mm_per_px))
        ph = int(round(sm.effective_height_mm / sm.scale_y_mm_per_px))
        # nota: pw/ph aqui sao do espaco de sizing; o build passa o canvas real via
        # from_uniform_scale. Este helper existe so para testes/uso direto.
        return cls(
            max(1, pw),
            max(1, ph),
            float(sm.effective_width_mm),
            float(sm.effective_height_mm),
        )

    @classmethod
    def from_physical_size(
        cls, pixel_width: int, pixel_height: int, width_mm: float, height_mm: float
    ) -> "CoordinateTransform":
        """Usa largura E altura fisicas informadas; mantem a proporcao da imagem
        ajustando para caber (escala uniforme = a menor das duas)."""
        if pixel_width <= 0 or pixel_height <= 0:
            raise ValueError("dimensoes_invalidas")
        if width_mm <= 0 or height_mm <= 0:
            raise ValueError("dimensoes_invalidas")
        escala = min(width_mm / pixel_width, height_mm / pixel_height)
        return cls(
            pixel_width,
            pixel_height,
            pixel_width * escala,
            pixel_height * escala,
        )

    # --- fatores -----------------------------------------------------------
    @property
    def scale_x(self) -> float:
        return self.width_mm / self.pixel_width

    @property
    def scale_y(self) -> float:
        return self.height_mm / self.pixel_height

    # --- pontos ----------------------------------------------------------------
    def pixel_to_mm(self, x: float, y: float) -> tuple[float, float]:
        return (x * self.scale_x, y * self.scale_y)

    def mm_to_pixel(self, x_mm: float, y_mm: float) -> tuple[float, float]:
        return (x_mm / self.scale_x, y_mm / self.scale_y)

    # --- geometrias ----------------------------------------------------------
    def polygon_to_mm(self, pts: list[list[float]]) -> list[list[float]]:
        return [[x * self.scale_x, y * self.scale_y] for x, y in pts]

    def bbox_to_mm(
        self, bbox: tuple[float, float, float, float]
    ) -> tuple[float, float, float, float]:
        x, y, w, h = bbox
        return (
            x * self.scale_x,
            y * self.scale_y,
            w * self.scale_x,
            h * self.scale_y,
        )

    def area_px_to_mm2(self, area_px: float) -> float:
        return area_px * self.scale_x * self.scale_y

    def length_px_to_mm(self, length_px: float) -> float:
        # escala uniforme na pratica; usa a media quando ha pequena diferenca
        return length_px * (self.scale_x + self.scale_y) / 2.0
