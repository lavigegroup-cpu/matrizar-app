"""20 fixtures geometricas da Fase 4 como ProcessedArtwork DIRETO (sem passar pela
pipeline de imagem). Isso isola o motor de bordado da digitizacao de imagem.

Cada artwork esta num espaco de 400x400 "pixels" e sera escalado para mm pelo build.
"""
from __future__ import annotations

import base64
import io
import math

W = H = 400


def _circulo(cx, cy, r, n=64):
    return [[cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)] for i in range(n)] + [
        [cx + r, cy]
    ]


def _ret(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def _faixa(pts, largura):
    """Poligono fino ao longo de uma polyline (aproximacao simples: offset vertical)."""
    cima = [[x, y - largura / 2] for x, y in pts]
    baixo = [[x, y + largura / 2] for x, y in reversed(pts)]
    return cima + baixo + [cima[0]]


def _estrela(cx, cy, R, r, pontas=5):
    pts = []
    for i in range(pontas * 2):
        ang = -math.pi / 2 + i * math.pi / pontas
        rad = R if i % 2 == 0 else r
        pts.append([cx + rad * math.cos(ang), cy + rad * math.sin(ang)])
    pts.append(pts[0])
    return pts


def _region(rid, polygon, holes=None, color="#202020", role="unknown"):
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    return {
        "id": rid,
        "color": color,
        "area": 0,
        "bounding_box": [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)],
        "polygon": polygon,
        "holes": holes or [],
        "suggested_role": role,
    }


def _art(*regions):
    return {
        "width_px": W,
        "height_px": H,
        "palette": sorted({r["color"] for r in regions}),
        "complexity": "simple",
        "background_removed": True,
        "simplification_level": "recomendada",
        "regions": list(regions),
    }


ARTWORKS: dict[str, dict] = {
    "01_linha_reta": _art(_region(1, _faixa([[40, 200], [360, 200]], 4))),
    "02_linha_curva": _art(
        _region(1, _faixa([[40 + i, 200 + 80 * math.sin(i / 60)] for i in range(0, 321, 8)], 4))
    ),
    "03_circulo": _art(_region(1, _circulo(200, 200, 130))),
    "04_anel": _art(_region(1, _circulo(200, 200, 150), holes=[_circulo(200, 200, 80)])),
    "05_quadrado": _art(_region(1, _ret(110, 110, 290, 290))),
    "06_retangulo_estreito": _art(_region(1, _ret(50, 190, 350, 210))),
    "07_letra_I": _art(_region(1, _ret(185, 60, 215, 340))),
    "08_letra_O": _art(_region(1, _circulo(200, 200, 130), holes=[_circulo(200, 200, 85)])),
    "09_letra_A": _art(
        _region(
            1,
            [[200, 50], [320, 350], [270, 350], [245, 270], [155, 270], [130, 350], [80, 350], [200, 50]],
            holes=[[[200, 140], [230, 235], [170, 235], [200, 140]]],
        )
    ),
    "10_letra_B": _art(
        _region(
            1,
            _ret(90, 60, 250, 340),
            holes=[_ret(150, 95, 225, 185), _ret(150, 215, 225, 305)],
        )
    ),
    "11_coracao": _art(
        _region(
            1,
            _circulo(150, 160, 70)[:33] + _circulo(250, 160, 70)[32:] + [[200, 330], _circulo(150, 160, 70)[0]],
        )
    ),
    "12_estrela": _art(_region(1, _estrela(200, 210, 150, 62))),
    "13_regiao_irregular": _art(
        _region(
            1,
            [[60, 150], [140, 60], [220, 120], [320, 90], [300, 220],
             [340, 320], [200, 290], [110, 330], [80, 230], [60, 150]],
        )
    ),
    "14_duas_regioes": _art(
        _region(1, _circulo(120, 200, 70), color="#803030"),
        _region(2, _ret(240, 130, 360, 270), color="#803030"),
    ),
    # region 2 e uma mancha sub-feature: com o sizing por bbox-da-arte (largura
    # pedida = arte visivel), a escala fica ~0.44 mm/px, entao r=0.5px ~ 0.44mm de
    # diametro -> area << min_feature^2 -> TOO_SMALL -> SKIPPED.
    "15_elemento_minusculo": _art(
        _region(1, _ret(120, 120, 300, 300), color="#c0c0c0"),
        _region(2, _circulo(210, 210, 0.5), color="#202020"),
    ),
    "16_elemento_com_buraco": _art(
        _region(1, _ret(80, 100, 320, 300), holes=[_circulo(200, 200, 40)])
    ),
    "17_curva_fechada": _art(
        _region(
            1,
            _faixa(
                [
                    [200 + 110 * math.cos(t / 12) * (1 + 0.22 * math.sin(t / 3)),
                     200 + 110 * math.sin(t / 12) * (1 + 0.22 * math.sin(t / 3))]
                    for t in range(0, 76)
                ],
                4,
            ),
        )
    ),
    "18_linha_muitos_pontos": _art(
        _region(1, _faixa([[20 + i, 200 + 60 * math.sin(i / 10)] for i in range(0, 360, 3)], 4))
    ),
    "19_poligono_invalido": _art(
        # ampulheta auto-tocante -> forca reparo de geometria
        _region(1, [[80, 80], [320, 80], [80, 320], [320, 320], [80, 80]])
    ),
    "20_faixa_largura_variavel": _art(
        _region(1, [[40, 205], [360, 150], [360, 175], [40, 235], [40, 205]])
    ),
}


def _png_do_artwork(art: dict) -> str:
    from PIL import Image, ImageDraw

    esc = 0.8
    img = Image.new("RGB", (int(W * esc), int(H * esc)), (251, 247, 242))
    d = ImageDraw.Draw(img)
    for r in art["regions"]:
        try:
            rgb = tuple(int(r["color"].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            rgb = (120, 120, 120)
        d.polygon([(x * esc, y * esc) for x, y in r["polygon"]], fill=rgb)
        for h in r["holes"]:
            d.polygon([(x * esc, y * esc) for x, y in h], fill=(251, 247, 242))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()
