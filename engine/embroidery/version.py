"""Versoes e convencoes do motor de bordado (independente do motor de imagem)."""
from __future__ import annotations

# Motor de bordado — separado de IMAGE_ENGINE_VERSION ("image-v1").
#   embroidery-v1          : Fase 4 (representacao interna + running experimental)
#   embroidery-v2-running  : Fase 5 (running stitch profissional)
#   embroidery-v3-fill     : Fase 6 (fill / tatami)
#   embroidery-v4-satin    : Fase 7 (satin stitch)
#   embroidery-v5-fabric   : Fase 8 (underlay + pull compensation + presets por tecido)
#   embroidery-v6-sequence : Fase 9 (sequenciamento global + travel + jumps/trims/color changes)
#   embroidery-v7-simulation : Fase 10 (simulacao dos global_commands + timeline + preview final)
#   embroidery-v8-dst        : Fase 11 (exportador DST — tradutor de global_commands)
#   embroidery-v9-pes-jef    : Fase 12 (exportadores PES + JEF, mesma arquitetura)
EMBROIDERY_ENGINE_VERSION = "embroidery-v9-pes-jef"

SIMULATION_RENDERER_VERSION = "sim-render-1"
TIMING_PROFILE_VERSION = "timing-1"

# Versoes dos encoders — independentes da versao do motor.
EXPORTER_DST_VERSION = "dst-v1"
EXPORTER_PES_VERSION = "pes-v1"     # PES formato "#PES0001" (v1) — amplamente compativel
EXPORTER_JEF_VERSION = "jef-v1"

# Fase 13 — versao da infraestrutura de calibracao fisica (independente do motor).
CALIBRATION_VERSION = "calibration-v1"

# Estados de validacao de um preset / combinacao maquina+formato+tecido / perfil.
# NUNCA promover para VERIFIED sem bordado fisico aprovado (Fase 13B+).
VALIDATION_STATUS = ("UNVERIFIED", "TESTING", "VERIFIED", "REJECTED")

# Versao do schema JSON do EmbroideryPattern persistido.
# v2/v3 do engine sao retrocompativeis: so adicionam campos opcionais
# (object.status, object.stitch_summary), entao o schema segue 1 e patterns
# antigos continuam legiveis.
PATTERN_SCHEMA_VERSION = 1

# Sistema de coordenadas interno (ver docs/fase-4.md):
#   - origem: canto superior esquerdo da area do bordado
#   - eixo X: para a direita (mm)
#   - eixo Y: para baixo (mm)
#   - unidade: milimetros
# Os exportadores futuros (DST/PES/JEF) convertem/espelham conforme o formato.
COORDINATE_SYSTEM = {
    "origin": "top-left",
    "x": "right",
    "y": "down",
    "units": "mm",
}
