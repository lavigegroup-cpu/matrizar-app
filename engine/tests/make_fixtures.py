"""Gera as 10 imagens de teste da Fase 3 de forma deterministica.

Rode:  python -m tests.make_fixtures      (a partir de /engine)
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def _font(size: int):
    for caminho in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(caminho, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _save(img: Image.Image, nome: str) -> None:
    os.makedirs(DIR, exist_ok=True)
    img.save(os.path.join(DIR, nome))


def f01_texto_preto_fundo_branco():
    img = Image.new("RGB", (480, 180), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 55), "BORDADO", fill="black", font=_font(70))
    _save(img, "01_texto_preto.png")


def f02_nome_cursivo():
    img = Image.new("RGB", (420, 180), "white")
    d = ImageDraw.Draw(img)
    d.text((40, 60), "Marina", fill=(40, 30, 60), font=_font(64))
    # baseline ondulada para simular cursiva
    for x in range(30, 390):
        y = int(140 + 8 * np.sin(x / 22))
        d.point((x, y), fill=(40, 30, 60))
    _save(img, "02_nome_cursivo.png")


def f03_flor_3_cores():
    img = Image.new("RGB", (300, 300), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([145, 150, 155, 260], fill=(60, 140, 70))  # caule
    for ang in range(0, 360, 60):
        cx = 150 + 55 * np.cos(np.radians(ang))
        cy = 120 + 55 * np.sin(np.radians(ang))
        d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(230, 120, 160))  # petala
    d.ellipse([120, 90, 180, 150], fill=(245, 205, 70))  # miolo
    _save(img, "03_flor_3_cores.png")


def f04_coracao():
    img = Image.new("RGB", (260, 240), "white")
    d = ImageDraw.Draw(img)
    d.ellipse([40, 40, 140, 140], fill=(200, 40, 60))
    d.ellipse([120, 40, 220, 140], fill=(200, 40, 60))
    d.polygon([(52, 110), (208, 110), (130, 210)], fill=(200, 40, 60))
    _save(img, "04_coracao.png")


def f05_logo_2_cores():
    img = Image.new("RGB", (280, 280), "white")
    d = ImageDraw.Draw(img)
    d.ellipse([30, 30, 250, 250], fill=(20, 120, 120))
    d.text((95, 95), "M", fill="white", font=_font(110))
    _save(img, "05_logo_2_cores.png")


def f06_logo_com_ilhas():
    img = Image.new("RGB", (300, 300), "white")
    d = ImageDraw.Draw(img)
    d.ellipse([40, 40, 260, 260], fill=(120, 60, 150))
    d.text((110, 100), "A", fill="white", font=_font(120))
    rng = np.random.default_rng(6)
    for _ in range(40):  # ilhas minusculas espalhadas
        x, y = rng.integers(0, 300, 2)
        d.ellipse([x, y, x + 2, y + 2], fill=(200, 40, 40))
    _save(img, "06_logo_ilhas.png")


def f07_desenho_infantil():
    img = Image.new("RGB", (320, 260), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([90, 130, 230, 230], fill=(230, 180, 90))    # casa
    d.polygon([(80, 130), (240, 130), (160, 60)], fill=(200, 70, 60))  # telhado
    d.rectangle([150, 175, 185, 230], fill=(120, 80, 50))    # porta
    d.ellipse([255, 25, 300, 70], fill=(250, 210, 60))       # sol
    _save(img, "07_desenho_infantil.png")


def f08_transparencia():
    img = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([40, 40, 200, 200], fill=(60, 130, 200, 255))
    d.text((92, 92), "B", fill=(255, 255, 255, 255), font=_font(80))
    _save(img, "08_transparencia.png")


def f09_arte_fundo_branco():
    img = Image.new("RGB", (300, 220), "white")
    d = ImageDraw.Draw(img)
    d.ellipse([50, 40, 150, 140], fill=(210, 90, 70))
    d.rectangle([150, 90, 250, 170], fill=(70, 130, 90))
    d.polygon([(120, 30), (200, 30), (160, 90)], fill=(240, 200, 80))
    _save(img, "09_arte_fundo_branco.png")


def f10_foto_complexa():
    rng = np.random.default_rng(10)
    base = np.zeros((260, 320, 3), dtype=np.uint8)
    gx = np.linspace(0, 255, 320)[None, :, None]
    gy = np.linspace(0, 255, 260)[:, None, None]
    base = (0.4 * gx + 0.4 * gy + 40).astype(np.uint8).repeat(3, axis=2)
    img = Image.fromarray(base, "RGB")
    d = ImageDraw.Draw(img)
    for _ in range(120):
        x, y = rng.integers(0, 320), rng.integers(0, 260)
        r = rng.integers(4, 22)
        cor = tuple(int(c) for c in rng.integers(0, 255, 3))
        d.ellipse([x - r, y - r, x + r, y + r], fill=cor)
    arr = np.asarray(img).astype(np.int16)
    arr += rng.integers(-18, 18, arr.shape)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    _save(img, "10_foto_complexa.png")


TODAS = [
    f01_texto_preto_fundo_branco, f02_nome_cursivo, f03_flor_3_cores, f04_coracao,
    f05_logo_2_cores, f06_logo_com_ilhas, f07_desenho_infantil, f08_transparencia,
    f09_arte_fundo_branco, f10_foto_complexa,
]


def gerar_todas() -> list[str]:
    for fn in TODAS:
        fn()
    return sorted(os.listdir(DIR))


if __name__ == "__main__":
    print("Geradas:", gerar_todas())
