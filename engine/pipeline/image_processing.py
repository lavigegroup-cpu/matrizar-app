"""Etapas A-E da pipeline: load, normalize, denoise, contrast, background.

Cada funcao recebe e devolve um numpy array RGBA uint8 (H, W, 4), exceto `load`
que parte dos bytes crus. O canal alpha carrega a mascara de fundo removido.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageFilter, ImageOps
from skimage.filters import gaussian

from .settings import get_settings


# ----------------------------------------------------------------------------
# A. LOAD
# ----------------------------------------------------------------------------
def load(data: bytes) -> np.ndarray:
    """Decodifica bytes -> RGBA uint8. Corrige orientacao EXIF. Preserva alpha."""
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception as exc:  # noqa: BLE001
        raise ValueError("imagem_invalida") from exc

    # EXIF orientation (fotos de celular vem giradas).
    img = ImageOps.exif_transpose(img)

    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
    else:
        img = img.convert("RGB").convert("RGBA")

    arr = np.asarray(img, dtype=np.uint8)
    if arr.ndim != 3 or arr.shape[2] != 4:
        raise ValueError("imagem_invalida")
    if arr.shape[0] < 8 or arr.shape[1] < 8:
        raise ValueError("imagem_pequena_demais")
    return arr.copy()


# ----------------------------------------------------------------------------
# B. NORMALIZE
# ----------------------------------------------------------------------------
def normalize(rgba: np.ndarray, max_dim: int | None = None) -> np.ndarray:
    """Limita a resolucao do lado maior preservando a proporcao. Nunca amplia."""
    if max_dim is None:
        max_dim = get_settings().max_dim
    h, w = rgba.shape[:2]
    lado = max(h, w)
    if lado <= max_dim:
        return rgba
    escala = max_dim / lado
    nw, nh = max(1, round(w * escala)), max(1, round(h * escala))
    img = Image.fromarray(rgba, mode="RGBA").resize((nw, nh), Image.LANCZOS)
    return np.asarray(img, dtype=np.uint8).copy()


# ----------------------------------------------------------------------------
# C. DENOISE
# ----------------------------------------------------------------------------
def denoise(rgba: np.ndarray, strength: float = 0.6) -> np.ndarray:
    """Suavizacao leve preservando bordas (mediana pequena + gaussiana muito suave)."""
    if strength <= 0:
        return rgba
    rgb = rgba[:, :, :3]
    a = rgba[:, :, 3]

    med = Image.fromarray(rgb, "RGB").filter(ImageFilter.MedianFilter(size=3))
    med_arr = np.asarray(med, dtype=np.float32) / 255.0
    blurred = gaussian(med_arr, sigma=0.5 * strength, channel_axis=2)
    out = np.clip(blurred * 255.0, 0, 255).astype(np.uint8)
    return np.dstack([out, a])


# ----------------------------------------------------------------------------
# D. CONTRAST
# ----------------------------------------------------------------------------
def contrast(rgba: np.ndarray, cutoff: float = 0.5) -> np.ndarray:
    """Autocontraste que PRESERVA a matiz. So considera pixels opacos.

    O `ImageOps.autocontrast` do PIL estica cada canal (R, G, B) de forma
    independente. Numa arte de uma cor so sobre fundo claro (ex.: logo/monograma
    vermelho), isso empurra o canal dominante do traco para 0 e transforma a arte
    em PRETO. Aqui usamos um unico (lo, hi) global, calculado sobre a luminancia
    dos pixels opacos, e aplicamos a MESMA transformacao linear nos tres canais.
    Assim o contraste melhora sem trocar a cor.
    """
    rgb = rgba[:, :, :3].astype(np.float32)
    opac = rgba[:, :, 3] >= 128
    if not opac.any():
        return rgba.copy()

    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2])[opac]
    lo, hi = np.percentile(lum, [cutoff, 100.0 - cutoff])
    if hi - lo < 1.0:
        return rgba.copy()

    escala = 255.0 / (hi - lo)
    ajustado = np.clip((rgb - lo) * escala, 0, 255).astype(np.uint8)
    # pixels transparentes ficam como estavam
    ajustado[~opac] = rgba[:, :, :3][~opac]
    return np.dstack([ajustado, rgba[:, :, 3]])


# ----------------------------------------------------------------------------
# E. BACKGROUND
# ----------------------------------------------------------------------------
def detectar_fundo(rgba: np.ndarray) -> tuple[bool, tuple[int, int, int] | None, float]:
    """Detecta fundo simples (uniforme) amostrando a borda da imagem.

    Retorna (tem_fundo, cor_fundo_rgb, fracao_da_area).
    """
    h, w = rgba.shape[:2]
    if rgba[:, :, 3].min() < 250:
        # Ja tem transparencia -> tratamos o transparente como "fundo".
        return True, None, float((rgba[:, :, 3] < 128).mean())

    rgb = rgba[:, :, :3].astype(np.int16)
    borda = np.concatenate(
        [
            rgb[0, :, :],
            rgb[-1, :, :],
            rgb[:, 0, :],
            rgb[:, -1, :],
        ],
        axis=0,
    )
    mediana = np.median(borda, axis=0)
    dist_borda = np.abs(borda - mediana).sum(axis=1)
    # Borda uniforme => provavelmente e fundo.
    uniforme = float((dist_borda < 30).mean())
    if uniforme < 0.75:
        return False, None, 0.0

    dist_full = np.abs(rgb - mediana).sum(axis=2)
    mask_fundo = dist_full < 32
    frac = float(mask_fundo.mean())
    tem_fundo = 0.03 < frac < 0.97
    return tem_fundo, tuple(int(c) for c in mediana), frac


def remover_fundo(rgba: np.ndarray) -> tuple[np.ndarray, bool]:
    """Remove fundo simples: torna transparente a regiao de fundo conectada as bordas.

    Conservador: so remove o que esta ligado a borda, para nao furar o desenho.
    """
    from scipy import ndimage

    h, w = rgba.shape[:2]
    tem_fundo, cor, _ = detectar_fundo(rgba)
    if not tem_fundo:
        return rgba, False

    if cor is None:
        # Transparencia ja existente: apenas normaliza (alpha 0/255).
        out = rgba.copy()
        out[:, :, 3] = np.where(out[:, :, 3] < 128, 0, 255).astype(np.uint8)
        return out, True

    rgb = rgba[:, :, :3].astype(np.int16)
    similar = np.abs(rgb - np.array(cor)).sum(axis=2) < 40

    # So o fundo tocando a borda vira transparente.
    borda_seed = np.zeros((h, w), dtype=bool)
    borda_seed[0, :] = borda_seed[-1, :] = borda_seed[:, 0] = borda_seed[:, -1] = True
    seed = similar & borda_seed
    if not seed.any():
        return rgba, False

    rotulos, _ = ndimage.label(similar)
    ids_fundo = np.unique(rotulos[seed])
    ids_fundo = ids_fundo[ids_fundo != 0]
    mask_fundo = np.isin(rotulos, ids_fundo)

    # Suaviza a borda da mascara para nao deixar serrilhado.
    mask_fg = ~mask_fundo
    mask_fg = ndimage.binary_closing(mask_fg, iterations=1)
    mask_fg = ndimage.binary_opening(mask_fg, iterations=1)

    out = rgba.copy()
    out[:, :, 3] = np.where(mask_fg, 255, 0).astype(np.uint8)
    return out, True
