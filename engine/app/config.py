"""Re-exporta a configuracao da pipeline para a camada de API."""
from __future__ import annotations

from pipeline.settings import (  # noqa: F401
    ENGINE_VERSION,
    EXTENSOES_ACEITAS,
    FORMATOS_ACEITOS,
    Settings,
    get_settings,
    settings,
)
