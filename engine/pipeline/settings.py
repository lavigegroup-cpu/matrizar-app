"""Configuracao compartilhada da pipeline. So env vars, defaults seguros."""
from __future__ import annotations

import os
from dataclasses import dataclass

ENGINE_VERSION = "image-v1"

FORMATOS_ACEITOS = {"image/png", "image/jpeg", "image/webp"}
EXTENSOES_ACEITAS = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class Settings:
    debug: bool = os.getenv("ENGINE_DEBUG", "false").lower() in ("1", "true", "yes")
    max_dim: int = int(os.getenv("ENGINE_MAX_DIM", "1024"))
    max_upload_bytes: int = int(os.getenv("ENGINE_MAX_UPLOAD_MB", "10")) * 1024 * 1024
    debug_dir: str = os.getenv("ENGINE_DEBUG_DIR", os.path.join(os.getcwd(), "_debug"))
    max_palette: int = 16
    small_region_frac: float = float(os.getenv("ENGINE_SMALL_REGION_FRAC", "0.0009"))


def get_settings() -> Settings:
    return Settings()


settings = get_settings()
