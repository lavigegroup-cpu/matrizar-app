"""Etapa F: analise e reducao de cores. Sem sklearn — usa scipy.cluster.vq."""
from __future__ import annotations

import numpy as np
from scipy.cluster.vq import kmeans2

RNG_SEED = 42


def _hex(rgb) -> str:
    r, g, b = (int(round(float(c))) for c in rgb[:3])
    return f"#{max(0,min(255,r)):02x}{max(0,min(255,g)):02x}{max(0,min(255,b)):02x}"


def mascara_opaca(rgba: np.ndarray) -> np.ndarray:
    return rgba[:, :, 3] >= 128


def contar_cores_aprox(rgba: np.ndarray, bits: int = 4) -> int:
    """Numero aproximado de cores principais (quantizando em blocos e ignorando raras)."""
    m = mascara_opaca(rgba)
    if not m.any():
        return 0
    rgb = rgba[:, :, :3][m]
    shift = 8 - bits
    q = (rgb >> shift) << shift
    cores, contagem = np.unique(q.reshape(-1, 3), axis=0, return_counts=True)
    total = contagem.sum()
    # ignora cores que representam menos de 0.5% da area
    significativas = contagem >= max(1, total * 0.005)
    return int(significativas.sum())


def paleta_sugerida(detectadas: int) -> list[int]:
    """Opcoes de reducao de cores adaptadas a arte (sempre MENOR que o detectado)."""
    if detectadas <= 3:
        return [max(1, detectadas)]
    base = [4, 5, 6, 8, 10, 12]
    opcoes = sorted({n for n in base if n < detectadas})
    return opcoes or [max(1, detectadas - 1)]


def recomendar_cores(detectadas: int, complexidade: float) -> int:
    if detectadas <= 4:
        return max(1, detectadas)
    alvo = 6 if complexidade < 0.5 else 5
    return int(min(detectadas, max(3, alvo)))


def _rgb(hexcor: str) -> tuple[int, int, int]:
    hexcor = hexcor.lstrip("#")
    return tuple(int(hexcor[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def aplicar_paleta(labels: np.ndarray, paleta: list[str], alpha_ref: np.ndarray) -> np.ndarray:
    """Reconstroi um RGBA a partir do mapa de indices + paleta. -1 vira transparente."""
    h, w = labels.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    for idx, cor in enumerate(paleta):
        m = labels == idx
        if not m.any():
            continue
        out[m, :3] = _rgb(cor)
        out[m, 3] = 255
    # preserva transparencia herdada onde o label ficou -1
    out[labels < 0, 3] = 0
    return out


def _lum(rgb) -> float:
    r, g, b = (float(v) / 255.0 for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.4152 * b


def colapsar_antialias(
    labels: np.ndarray, paleta: list[str], frac_max: float = 0.08
) -> tuple[np.ndarray, list[str], bool]:
    """Guarda conservadora: em arte quase-monocromatica (2 cores), se a 2a cor for
    minoria e parecer um blend anti-aliased entre a cor principal e o branco/fundo
    (borda serrilhada, costura de sobreposicao), funde-a na cor principal.

    Isso evita que uma cor fantasma parta um glifo conectado em pedacos e crie
    regioes-artefato. So age quando o criterio geometrico/colorimetrico e claro.
    """
    if len(paleta) != 2:
        return labels, paleta, False

    m = labels >= 0
    if not m.any():
        return labels, paleta, False
    cont = np.bincount(labels[m], minlength=2)
    if cont.min() == 0:
        return labels, paleta, False
    minor = int(np.argmin(cont))
    major = 1 - minor
    frac = cont[minor] / cont.sum()
    if frac >= frac_max:
        return labels, paleta, False

    c_major = np.array(_rgb(paleta[major]), dtype=np.float64)
    c_minor = np.array(_rgb(paleta[minor]), dtype=np.float64)
    if _lum(c_major) > 0.45:            # a cor "principal" precisa ser escura (tinta)
        return labels, paleta, False
    # minor ~ (1-t)*major + t*branco, com t consistente entre canais?
    denom = 255.0 - c_major
    denom[denom < 1.0] = 1.0
    t = (c_minor - c_major) / denom
    if not (0.12 <= float(t.mean()) <= 0.95):
        return labels, paleta, False
    if float(t.std()) > 0.18:           # nao e um blend limpo no eixo tinta->branco
        return labels, paleta, False

    novo = labels.copy()
    novo[labels == minor] = major
    novo[novo > minor] -= 1             # reindexa
    return novo, [paleta[major]], True


def reduzir_cores(rgba: np.ndarray, n: int) -> tuple[np.ndarray, list[str], np.ndarray]:
    """Reduz para <= n cores.

    Retorna (labels HxW int32 com -1 no transparente, paleta hex, rgba quantizado).
    """
    h, w = rgba.shape[:2]
    m = mascara_opaca(rgba)
    labels = np.full((h, w), -1, dtype=np.int32)
    if not m.any():
        return labels, [], rgba.copy()

    amostra = rgba[:, :, :3][m].astype(np.float64)
    n = max(1, min(int(n), 16, len(np.unique(amostra, axis=0))))

    if n == 1:
        centro = amostra.mean(axis=0, keepdims=True)
        idx = np.zeros(len(amostra), dtype=np.int32)
    else:
        centro, idx = kmeans2(
            amostra, n, minit="++", seed=RNG_SEED, missing="warn"
        )
        # remove centros vazios e reindexa
        usados, inv = np.unique(idx, return_inverse=True)
        centro = centro[usados]
        idx = inv.astype(np.int32)

    paleta = [_hex(c) for c in centro]
    labels[m] = idx

    quant = rgba.copy()
    flat = quant[:, :, :3][m]
    flat[:] = np.clip(centro[idx], 0, 255).astype(np.uint8)
    quant[:, :, :3][m] = flat
    return labels, paleta, quant
