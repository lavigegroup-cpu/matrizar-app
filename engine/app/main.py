"""API do motor de imagem — Fase 3.

Servico SEM estado: recebe os bytes da imagem + parametros, devolve JSON com
previews (base64) e a representacao intermediaria. Nao acessa Storage nem banco;
o backend Next cuida de autenticacao, ownership e persistencia.
"""
from __future__ import annotations

import os

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from pipeline.run import processar
from pipeline.settings import (
    ENGINE_VERSION,
    EXTENSOES_ACEITAS,
    FORMATOS_ACEITOS,
    get_settings,
)
from embroidery.build import build_pattern
from embroidery.pattern import EmbroideryPattern
from embroidery.export import (
    DSTExporter,
    DSTExportSettings,
    JEFExporter,
    JEFExportSettings,
    PESExporter,
    PESExportSettings,
)
from embroidery.version import (
    EMBROIDERY_ENGINE_VERSION,
    EXPORTER_DST_VERSION,
    EXPORTER_JEF_VERSION,
    EXPORTER_PES_VERSION,
)

app = FastAPI(title="Motor de Imagem — Matriz de Bordado", version=ENGINE_VERSION)

_origins = os.getenv("ENGINE_CORS_ORIGINS", "http://localhost:3000,http://localhost:3123")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

MENSAGENS = {
    "imagem_invalida": "Nao foi possivel ler esta imagem.",
    "imagem_pequena_demais": "A imagem e pequena demais para processar.",
    "arquivo_grande_demais": "O arquivo e maior que o limite permitido.",
    "formato_nao_suportado": "Envie um arquivo PNG, JPG ou WEBP.",
}


def _bool_opt(v: str | None) -> bool | None:
    if v is None or v.lower() in ("auto", ""):
        return None
    return v.lower() in ("1", "true", "yes", "sim")


def _int_opt(v: str | None) -> int | None:
    if v is None or v.lower() in ("auto", ""):
        return None
    try:
        return int(v)
    except ValueError:
        return None


@app.get("/health")
def health() -> dict:
    s = get_settings()
    return {
        "status": "ok",
        "engine_version": ENGINE_VERSION,
        "image_engine_version": ENGINE_VERSION,
        "embroidery_engine_version": EMBROIDERY_ENGINE_VERSION,
        "max_dim": s.max_dim,
        "max_upload_mb": s.max_upload_bytes // (1024 * 1024),
        "debug": s.debug,
    }


class BuildPatternRequest(BaseModel):
    processed_artwork: dict
    width_mm: float | None = None
    height_mm: float | None = None
    preserve_aspect_ratio: bool = True
    fabric: str | None = None
    art_type: str | None = None
    style: str | None = None
    fabric_preset: dict | None = None
    digitizing_preset: dict | None = None
    preset_version: int | None = None
    processed_checksum: str | None = None
    image_engine_version: str = "image-v1"
    hoop_mm: list[float] | None = None


@app.post("/build-pattern")
def build_pattern_endpoint(req: BuildPatternRequest) -> dict:
    """ProcessedArtwork + tamanho fisico -> EmbroideryPattern (representacao interna).

    Nao gera pontos reais de satin/fill nem exporta formato de maquina.
    """
    try:
        return build_pattern(
            req.processed_artwork,
            req.width_mm,
            req.height_mm,
            preserve_aspect_ratio=req.preserve_aspect_ratio,
            fabric=req.fabric,
            art_type=req.art_type,
            style=req.style,
            fabric_preset=req.fabric_preset,
            digitizing_preset=req.digitizing_preset,
            preset_version=req.preset_version,
            processed_checksum=req.processed_checksum,
            image_engine_version=req.image_engine_version,
            hoop_mm=tuple(req.hoop_mm) if req.hoop_mm else None,
        )
    except ValueError as exc:
        code = str(exc)
        msg = {
            "dimensoes_invalidas": "Dimensoes invalidas para o bordado.",
        }.get(code, "Nao conseguimos preparar esta arte para bordado.")
        raise HTTPException(status_code=422, detail=msg) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500, detail="Falha ao preparar o bordado."
        ) from exc


class ExportDSTRequest(BaseModel):
    pattern: dict                 # EmbroideryPattern serializado (com global_commands)
    design_name: str = "MATRIZ"
    center_design: bool = True
    strict_validation: bool = True


@app.post("/export/dst")
def export_dst_endpoint(req: ExportDSTRequest) -> dict:
    """global_commands do pattern -> arquivo .dst (base64) + metadados + validacao.

    Tradutor: nao recalcula pontos. Nao aceita caminho arbitrario — so o pattern.
    """
    try:
        pat = EmbroideryPattern.from_dict(req.pattern)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail="Pattern invalido.") from exc

    try:
        res = DSTExporter().export(
            pat,
            DSTExportSettings(
                design_name=req.design_name,
                center_design=req.center_design,
                strict_validation=req.strict_validation,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Falha ao exportar DST.") from exc

    out = res.to_dict(include_bytes=res.ok)
    out["exporter_dst_version"] = EXPORTER_DST_VERSION
    out["embroidery_engine_version"] = EMBROIDERY_ENGINE_VERSION
    if not res.ok:
        # 200 com ok=false para o backend web tratar; erros no corpo
        out["detail"] = "Pattern nao esta pronto para exportacao DST."
    return out


class ExportFmtRequest(BaseModel):
    pattern: dict
    design_name: str = "MATRIZ"
    center_design: bool = True
    strict_validation: bool = True


def _export_generico(req: ExportFmtRequest, Exporter, Settings, versao: str, fmt: str) -> dict:
    try:
        pat = EmbroideryPattern.from_dict(req.pattern)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail="Pattern invalido.") from exc
    try:
        res = Exporter().export(
            pat,
            Settings(
                design_name=req.design_name,
                center_design=req.center_design,
                strict_validation=req.strict_validation,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Falha ao exportar {fmt.upper()}.") from exc
    out = res.to_dict(include_bytes=res.ok)
    out[f"exporter_{fmt}_version"] = versao
    out["embroidery_engine_version"] = EMBROIDERY_ENGINE_VERSION
    if not res.ok:
        out["detail"] = f"Pattern nao esta pronto para exportacao {fmt.upper()}."
    return out


@app.post("/export/pes")
def export_pes_endpoint(req: ExportFmtRequest) -> dict:
    return _export_generico(req, PESExporter, PESExportSettings, EXPORTER_PES_VERSION, "pes")


@app.post("/export/jef")
def export_jef_endpoint(req: ExportFmtRequest) -> dict:
    return _export_generico(req, JEFExporter, JEFExportSettings, EXPORTER_JEF_VERSION, "jef")


class CalibrationKitRequest(BaseModel):
    fabric: str
    format: str
    machine: dict = {}
    thread: str = "poliester 40wt"
    needle: str = "75/11"
    stabilizer: str = "destacavel medio"
    fabric_preset: dict | None = None
    preset_version: int | None = None
    zip: bool = True


@app.post("/calibration/kit")
def calibration_kit_endpoint(req: CalibrationKitRequest) -> dict:
    """Fase 13A — gera o Kit de Calibracao (baseline). NAO altera nenhum preset."""
    import base64

    from embroidery.calibration import gerar_kit, montar_zip

    try:
        kit = gerar_kit(
            fabric=req.fabric, machine=req.machine, formato=req.format,
            thread=req.thread, needle=req.needle, stabilizer=req.stabilizer,
            fabric_preset=req.fabric_preset, preset_version=req.preset_version,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Falha ao gerar o kit de calibracao.") from exc

    out: dict = {
        "manifest": kit["manifest"],
        "ficha_html": kit["ficha_html"],
        "samples": [
            {k: v for k, v in s.items() if k != "file_bytes_base64"}
            for s in kit["samples"]
        ],
    }
    if req.zip:
        out["zip_base64"] = base64.b64encode(montar_zip(kit)).decode()
    return out


@app.post("/process")
async def process(
    file: UploadFile = File(...),
    remove_background: str | None = Form(default=None),
    target_colors: str | None = Form(default=None),
    simplification: str = Form(default="auto"),
    debug: str | None = Form(default=None),
) -> dict:
    ext = os.path.splitext((file.filename or "").lower())[1]
    ctype = (file.content_type or "").lower()
    if ctype not in FORMATOS_ACEITOS or ext not in EXTENSOES_ACEITAS:
        raise HTTPException(status_code=415, detail=MENSAGENS["formato_nao_suportado"])

    data = await file.read()
    s = get_settings()
    if len(data) > s.max_upload_bytes:
        raise HTTPException(status_code=413, detail=MENSAGENS["arquivo_grande_demais"])
    if len(data) < 64:
        raise HTTPException(status_code=422, detail=MENSAGENS["imagem_invalida"])

    quer_debug = _bool_opt(debug) is True or s.debug
    try:
        resultado = processar(
            data,
            remove_background=_bool_opt(remove_background),
            target_colors=_int_opt(target_colors),
            simplification=simplification or "auto",
            debug=quer_debug,
        )
    except ValueError as exc:
        code = str(exc)
        raise HTTPException(
            status_code=422, detail=MENSAGENS.get(code, "Nao foi possivel processar a imagem.")
        ) from exc

    return resultado
