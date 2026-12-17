"""Modelo explicito de tamanho da matriz.

Regra padrao do produto: PRESERVAR A PROPORCAO DA ARTE. Uma arte 1:1 com
`largura = 100 mm` vira `100 x 100 mm` (altura derivada), nunca `100 x 73`
por deformacao silenciosa.

O aspect ratio usado para o sizing e, preferencialmente, o do *bounding box da
arte visivel* (apos remocao de fundo) e nao o do canvas — uma PNG 1000x1000 com
um logo pequeno no centro nao deve virar um bordado quadrado por causa do vazio.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

# quando a bbox da arte ocupa menos que isto do canvas, ainda e confiavel;
# so rejeitamos casos degenerados (bbox quase nula ou quase sem altura/largura).
_MIN_BBOX_SIDE_PX = 3.0
_MIN_BBOX_AR = 0.02
_MAX_BBOX_AR = 50.0


@dataclass(frozen=True)
class SizeModel:
    # entradas / diagnostico
    source_canvas_aspect_ratio: float          # canvas_w / canvas_h
    artwork_bbox_aspect_ratio: float | None     # bbox da arte visivel (w/h), quando confiavel
    source_aspect_ratio: float                  # o que foi de fato usado no sizing
    aspect_ratio_source: str                    # "artwork_bbox" | "canvas"
    requested_width_mm: float | None
    requested_height_mm: float | None
    preserve_aspect_ratio: bool
    # saidas
    effective_width_mm: float                   # largura fisica da ARTE VISIVEL
    effective_height_mm: float                  # altura fisica da ARTE VISIVEL
    scale_x_mm_per_px: float                    # canvas px -> mm
    scale_y_mm_per_px: float
    distorted: bool                             # True se escala anisotropica (preserve=False)
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        d = asdict(self)
        d["warnings"] = list(self.warnings)
        d["scale_x"] = round(self.scale_x_mm_per_px, 6)
        d["scale_y"] = round(self.scale_y_mm_per_px, 6)
        d["aspect_scale_delta"] = round(
            abs(self.scale_x_mm_per_px - self.scale_y_mm_per_px), 8
        )
        return d

    @staticmethod
    def _bbox_confiavel(bbox_px: tuple[float, float] | None) -> bool:
        if not bbox_px:
            return False
        w, h = float(bbox_px[0]), float(bbox_px[1])
        if w < _MIN_BBOX_SIDE_PX or h < _MIN_BBOX_SIDE_PX:
            return False
        ar = w / h
        return _MIN_BBOX_AR <= ar <= _MAX_BBOX_AR

    @classmethod
    def resolve(
        cls,
        *,
        canvas_px: tuple[int, int],
        requested_width_mm: float | None = None,
        requested_height_mm: float | None = None,
        preserve_aspect_ratio: bool = True,
        artwork_bbox_px: tuple[float, float] | None = None,
    ) -> "SizeModel":
        cw, ch = int(canvas_px[0]), int(canvas_px[1])
        if cw <= 0 or ch <= 0:
            raise ValueError("dimensoes_invalidas")

        canvas_ar = cw / ch
        bbox_ar: float | None = None
        if artwork_bbox_px and artwork_bbox_px[0] > 0 and artwork_bbox_px[1] > 0:
            bbox_ar = float(artwork_bbox_px[0]) / float(artwork_bbox_px[1])

        usa_bbox = cls._bbox_confiavel(artwork_bbox_px)
        if usa_bbox:
            sizing_w_px, sizing_h_px = (
                float(artwork_bbox_px[0]),  # type: ignore[index]
                float(artwork_bbox_px[1]),  # type: ignore[index]
            )
            ar_source = "artwork_bbox"
        else:
            sizing_w_px, sizing_h_px = float(cw), float(ch)
            ar_source = "canvas"
        source_ar = sizing_w_px / sizing_h_px

        warns: list[str] = []

        if not preserve_aspect_ratio:
            if requested_width_mm is None or requested_height_mm is None:
                raise ValueError("dimensoes_invalidas")
            eff_w = float(requested_width_mm)
            eff_h = float(requested_height_mm)
            scale_x = eff_w / sizing_w_px
            scale_y = eff_h / sizing_h_px
            distorted = abs(scale_x - scale_y) > 1e-6
            if distorted:
                warns.append("SIZE_ASPECT_RATIO_OVERRIDDEN")
            return cls(
                source_canvas_aspect_ratio=round(canvas_ar, 6),
                artwork_bbox_aspect_ratio=round(bbox_ar, 6) if bbox_ar else None,
                source_aspect_ratio=round(source_ar, 6),
                aspect_ratio_source=ar_source,
                requested_width_mm=float(requested_width_mm),
                requested_height_mm=float(requested_height_mm),
                preserve_aspect_ratio=False,
                effective_width_mm=round(eff_w, 4),
                effective_height_mm=round(eff_h, 4),
                scale_x_mm_per_px=scale_x,
                scale_y_mm_per_px=scale_y,
                distorted=distorted,
                warnings=tuple(warns),
            )

        # --- preserve_aspect_ratio = True: escala UNIFORME ---
        if requested_width_mm and requested_width_mm > 0:
            scale = float(requested_width_mm) / sizing_w_px
            if (
                requested_height_mm
                and requested_height_mm > 0
                and abs(requested_height_mm - sizing_h_px * scale) > 0.05
            ):
                warns.append("SIZE_HEIGHT_RECOMPUTED_FROM_WIDTH")
        elif requested_height_mm and requested_height_mm > 0:
            scale = float(requested_height_mm) / sizing_h_px
        else:
            raise ValueError("dimensoes_invalidas")

        eff_w = sizing_w_px * scale
        eff_h = sizing_h_px * scale
        return cls(
            source_canvas_aspect_ratio=round(canvas_ar, 6),
            artwork_bbox_aspect_ratio=round(bbox_ar, 6) if bbox_ar else None,
            source_aspect_ratio=round(source_ar, 6),
            aspect_ratio_source=ar_source,
            requested_width_mm=(
                float(requested_width_mm) if requested_width_mm else None
            ),
            requested_height_mm=(
                float(requested_height_mm) if requested_height_mm else None
            ),
            preserve_aspect_ratio=True,
            effective_width_mm=round(eff_w, 4),
            effective_height_mm=round(eff_h, 4),
            scale_x_mm_per_px=scale,
            scale_y_mm_per_px=scale,
            distorted=False,
            warnings=tuple(warns),
        )
