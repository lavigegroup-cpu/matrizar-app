"""Orquestrador da pipeline da Fase 3 (fundacao visual, sem pontos de bordado)."""
from __future__ import annotations

import base64
import hashlib
import os
import time

import numpy as np
from PIL import Image

from . import color as colormod
from .analyze import analisar, classificar
from .image_processing import contrast, denoise, load, normalize, remover_fundo
from .regions import limpar_ilhas, montar_artwork
from .preview import preview_processado, preview_regioes, preview_sobre_fundo
from .settings import ENGINE_VERSION, get_settings

NIVEL_POR_COMPLEXIDADE = {
    "simple": "leve",
    "medium": "recomendada",
    "complex": "forte",
    "photo_like": "forte",
}
FATOR_ILHA = {"leve": 0.6, "recomendada": 1.0, "forte": 1.8}


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _salvar_debug(nome: str, png: bytes, pasta: str) -> None:
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, f"{nome}.png"), "wb") as fh:
        fh.write(png)


def _png_de_rgba(rgba: np.ndarray) -> bytes:
    import io

    buf = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, format="PNG")
    return buf.getvalue()


def processar(
    data: bytes,
    *,
    remove_background: bool | None = None,
    target_colors: int | None = None,
    simplification: str = "auto",
    debug: bool = False,
) -> dict:
    s = get_settings()
    if len(data) > s.max_upload_bytes:
        raise ValueError("arquivo_grande_demais")

    t0 = time.perf_counter()
    checksum = hashlib.sha256(data).hexdigest()
    tempos: dict[str, float] = {}

    def marca(nome: str, inicio: float) -> None:
        tempos[nome] = round((time.perf_counter() - inicio) * 1000, 1)

    # A. LOAD
    t = time.perf_counter()
    rgba0 = load(data)
    marca("load", t)

    # B. NORMALIZE
    t = time.perf_counter()
    rgba_norm = normalize(rgba0)
    marca("normalize", t)

    # 4-5. ANALISE + COMPLEXIDADE
    t = time.perf_counter()
    analise = analisar(rgba0, rgba_norm)
    complexidade = classificar(analise)
    marca("analyze", t)

    # C. DENOISE  /  D. CONTRAST
    t = time.perf_counter()
    trabalho = denoise(rgba_norm, strength=0.5 if complexidade == "simple" else 0.8)
    trabalho = contrast(trabalho, cutoff=0.5)
    marca("denoise_contrast", t)

    # E. BACKGROUND
    t = time.perf_counter()
    if remove_background is None:
        deve_remover = analise.has_background
    else:
        deve_remover = bool(remove_background)
    if deve_remover:
        trabalho, bg_removido = remover_fundo(trabalho)
    else:
        bg_removido = False
    marca("background", t)

    # nivel de simplificacao
    nivel = simplification
    if nivel == "auto":
        nivel = NIVEL_POR_COMPLEXIDADE.get(complexidade, "recomendada")
    if nivel not in FATOR_ILHA:
        nivel = "recomendada"

    # F. COLOR REDUCTION
    t = time.perf_counter()
    if target_colors is None:
        n_cores = colormod.recomendar_cores(analise.detected_colors, analise.complexity_score)
    else:
        n_cores = max(1, min(int(target_colors), 16))
    labels, paleta, _quant = colormod.reduzir_cores(trabalho, n_cores)
    marca("color_reduction", t)

    # G. SMALL REGION CLEANUP  (so no processed, nunca no original)
    t = time.perf_counter()
    total_px = labels.shape[0] * labels.shape[1]
    area_min = max(8, int(total_px * s.small_region_frac * FATOR_ILHA[nivel]))
    labels, removidas = limpar_ilhas(labels, area_min)
    # guarda: 2a cor fantasma de anti-aliasing em arte quase-monocromatica.
    # Rodar DEPOIS da limpeza de ilhas — antes, o halo serrilhado de todas as
    # bordas infla a fracao da 2a cor.
    labels, paleta, _antialias_merged = colormod.colapsar_antialias(labels, paleta)
    quant = colormod.aplicar_paleta(labels, paleta, trabalho[:, :, 3])
    marca("small_region_cleanup", t)

    # H-J. SEGMENTACAO + CONTORNOS + VETORIZACAO
    t = time.perf_counter()
    artwork = montar_artwork(quant, labels, paleta, nivel, bg_removido)
    marca("regions", t)

    # K. PREVIEWS
    t = time.perf_counter()
    png_processado = preview_processado(quant)
    png_sobre_fundo = preview_sobre_fundo(quant)
    png_regioes = preview_regioes(artwork)
    marca("preview", t)

    tempos["total"] = round((time.perf_counter() - t0) * 1000, 1)

    # DEBUG (nunca publico; apenas quando DEBUG=true)
    debug_artifacts: dict[str, str] = {}
    if debug:
        pasta = os.path.join(s.debug_dir, checksum[:12])
        pares = {
            "01_original": _png_de_rgba(rgba0),
            "02_normalized": _png_de_rgba(rgba_norm),
            "03_background": _png_de_rgba(trabalho),
            "04_quantized": _png_de_rgba(quant),
            "05_segments": png_regioes,
            "06_contours": png_regioes,
            "07_processed": png_processado,
        }
        for nome, png in pares.items():
            _salvar_debug(nome, png, pasta)
            debug_artifacts[nome] = _b64(png)

    detected = analise.detected_colors
    regioes_dict = artwork.to_dict()["regions"]

    # extensao visivel da arte (uniao das bboxes das regioes) — base p/ o sizing,
    # preferivel ao canvas quando ha muito espaco vazio.
    _bbx0 = _bby0 = 1e18
    _bbx1 = _bby1 = -1e18
    for _r in artwork.regions:
        _x, _y, _w, _h = _r.bounding_box
        _bbx0 = min(_bbx0, _x); _bby0 = min(_bby0, _y)
        _bbx1 = max(_bbx1, _x + _w); _bby1 = max(_bby1, _y + _h)
    if _bbx1 > _bbx0 and _bby1 > _bby0:
        _abw, _abh = _bbx1 - _bbx0, _bby1 - _bby0
        artwork_bbox = {
            "x": int(_bbx0), "y": int(_bby0),
            "width": int(_abw), "height": int(_abh),
        }
        artwork_bbox_aspect_ratio = round(_abw / _abh, 5)
    else:
        artwork_bbox = None
        artwork_bbox_aspect_ratio = None
    source_canvas_aspect_ratio = round(artwork.width / max(1, artwork.height), 5)

    return {
        "engine_version": ENGINE_VERSION,
        "input_checksum": checksum,
        "analysis": analise.to_dict(),
        "complexity": complexidade,
        # bloco pronto para o /build-pattern (Fase 4) — coordenadas em pixels
        "processed_artwork": {
            "width_px": artwork.width,
            "height_px": artwork.height,
            "palette": paleta,
            "complexity": complexidade,
            "background_removed": bg_removido,
            "simplification_level": nivel,
            "regions": regioes_dict,
            "artwork_bbox": artwork_bbox,
            "artwork_bbox_aspect_ratio": artwork_bbox_aspect_ratio,
            "source_canvas_aspect_ratio": source_canvas_aspect_ratio,
        },
        "processed": {
            "width": artwork.width,
            "height": artwork.height,
            "png_base64": _b64(png_processado),
        },
        "preview": {"png_base64": _b64(png_sobre_fundo)},
        "regions_preview": {"png_base64": _b64(png_regioes)},
        "palette": paleta,
        "detected_colors": detected,
        "selected_colors": len(paleta),
        "suggested_palette_sizes": colormod.paleta_sugerida(detected),
        "recommended_colors": colormod.recomendar_cores(detected, analise.complexity_score),
        "background_removed": bg_removido,
        "simplification_level": nivel,
        "small_regions_removed": removidas,
        "regions": regioes_dict,
        "artwork_bbox": artwork_bbox,
        "artwork_bbox_aspect_ratio": artwork_bbox_aspect_ratio,
        "source_canvas_aspect_ratio": source_canvas_aspect_ratio,
        "processing_metadata": {
            "timings_ms": tempos,
            "area_min_ilha_px": area_min,
            "n_regioes": len(artwork.regions),
            "antialias_color_merged": bool(_antialias_merged),
        },
        "debug_artifacts": debug_artifacts,
    }
