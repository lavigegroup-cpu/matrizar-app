import numpy as np
from PIL import Image

from pipeline.image_processing import (
    contrast,
    denoise,
    detectar_fundo,
    load,
    normalize,
    remover_fundo,
)
from tests.conftest import png_bytes


def test_load_rgb_vira_rgba():
    arr = load(png_bytes(Image.new("RGB", (40, 30), "white")))
    assert arr.shape == (30, 40, 4)
    assert arr[:, :, 3].min() == 255


def test_load_preserva_alpha():
    img = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    img.putpixel((10, 10), (255, 0, 0, 255))
    arr = load(png_bytes(img))
    assert arr[:, :, 3].min() == 0
    assert arr[10, 10, 3] == 255


def test_load_grayscale():
    arr = load(png_bytes(Image.new("L", (16, 16), 128)))
    assert arr.shape[2] == 4


def test_load_exif_orientation():
    # imagem 40x20; orientation=6 => deve virar 20x40 apos exif_transpose
    img = Image.new("RGB", (40, 20), "white")
    exif = img.getexif()
    exif[274] = 6
    import io

    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    arr = load(buf.getvalue())
    assert arr.shape[0] == 40 and arr.shape[1] == 20


def test_load_rejeita_lixo():
    import pytest

    with pytest.raises(ValueError):
        load(b"isto nao e imagem")


def test_normalize_reduz_lado_maior():
    grande = np.zeros((2000, 1000, 4), dtype=np.uint8)
    grande[:, :, 3] = 255
    out = normalize(grande, max_dim=500)
    assert max(out.shape[:2]) == 500
    assert abs((out.shape[0] / out.shape[1]) - 2.0) < 0.05


def test_normalize_nao_amplia():
    pequena = np.zeros((100, 80, 4), dtype=np.uint8)
    out = normalize(pequena, max_dim=1024)
    assert out.shape == pequena.shape


def test_denoise_preserva_forma():
    a = np.zeros((60, 60, 4), dtype=np.uint8)
    a[20:40, 20:40, :3] = 255
    a[:, :, 3] = 255
    out = denoise(a, strength=0.6)
    assert out.shape == a.shape
    assert out[30, 30, :3].mean() > 200  # centro do quadrado continua claro


def test_contrast_nao_quebra():
    a = np.full((30, 30, 4), 128, dtype=np.uint8)
    a[:, :, 3] = 255
    assert contrast(a).shape == a.shape


def test_detectar_fundo_branco():
    a = np.full((80, 80, 4), 255, dtype=np.uint8)
    a[30:50, 30:50, :3] = (200, 40, 60)
    tem, cor, frac = detectar_fundo(a)
    assert tem is True
    assert frac > 0.5


def test_detectar_fundo_ausente_em_foto():
    rng = np.random.default_rng(1)
    a = np.dstack([rng.integers(0, 255, (60, 60, 3), dtype=np.uint8),
                   np.full((60, 60), 255, np.uint8)])
    tem, _, _ = detectar_fundo(a)
    assert tem is False


def test_remover_fundo_logo_branco():
    a = np.full((100, 100, 4), 255, dtype=np.uint8)
    a[25:75, 25:75, :3] = (20, 120, 120)
    out, removido = remover_fundo(a)
    assert removido is True
    assert out[5, 5, 3] == 0        # canto = fundo removido
    assert out[50, 50, 3] == 255    # centro do logo preservado


def test_remover_fundo_nao_fura_desenho():
    # buraco interno da mesma cor do fundo NAO deve virar transparente
    a = np.full((100, 100, 4), 255, dtype=np.uint8)
    a[20:80, 20:80, :3] = (10, 10, 10)
    a[45:55, 45:55, :3] = (255, 255, 255)  # buraco branco no meio
    out, _ = remover_fundo(a)
    assert out[50, 50, 3] == 255  # o "buraco" interno continua opaco
