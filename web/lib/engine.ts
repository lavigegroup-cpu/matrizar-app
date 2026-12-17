const ENGINE_URL = process.env.ENGINE_URL ?? "http://localhost:8000";

export interface RegiaoEngine {
  id: number;
  color: string;
  area: number;
  bounding_box: [number, number, number, number];
  holes: number;
  complexity: number;
  polygon: number[][];
  suggested_role: "line" | "narrow_region" | "filled_region" | "unknown";
}

export interface ResultadoEngine {
  engine_version: string;
  input_checksum: string;
  analysis: {
    original_width: number;
    original_height: number;
    aspect_ratio: number;
    detected_colors: number;
    has_transparency: boolean;
    contrast: number;
    complexity_score: number;
    has_background: boolean;
    small_regions_estimate: number;
    edge_density: number;
  };
  complexity: "simple" | "medium" | "complex" | "photo_like";
  processed: { width: number; height: number; png_base64: string };
  preview: { png_base64: string };
  regions_preview: { png_base64: string };
  palette: string[];
  detected_colors: number;
  selected_colors: number;
  suggested_palette_sizes: number[];
  recommended_colors: number;
  background_removed: boolean;
  simplification_level: "leve" | "recomendada" | "forte";
  small_regions_removed: number;
  regions: RegiaoEngine[];
  processing_metadata: Record<string, unknown>;
  processed_artwork: ProcessedArtwork;
  /** proporção (largura/altura) da arte visível — base p/ o sizing preservando proporção */
  artwork_bbox_aspect_ratio?: number | null;
  source_canvas_aspect_ratio?: number | null;
}

export interface ProcessedArtwork {
  width_px: number;
  height_px: number;
  palette: string[];
  complexity: string;
  background_removed: boolean;
  simplification_level: string;
  regions: RegiaoEngine[];
  artwork_bbox_aspect_ratio?: number | null;
  source_canvas_aspect_ratio?: number | null;
}

export interface OpcoesPattern {
  widthMm: number;
  heightMm: number;
  fabric?: string | null;
  artType?: string | null;
  style?: string | null;
  fabricPreset?: Record<string, unknown> | null;
  presetVersion?: number | null;
  processedChecksum?: string | null;
  hoopMm?: [number, number] | null;
}

export interface ResultadoPattern {
  schema_version: number;
  embroidery_engine_version: string;
  checksum: string;
  pattern: Record<string, unknown>;
  plan: Record<string, unknown>;
  validation: { ok: boolean; errors: unknown[]; warnings: unknown[]; infos: unknown[] };
  metrics: Record<string, number | string | null>;
  hoop: {
    fits: boolean;
    pattern_width_mm: number;
    pattern_height_mm: number;
    overflow_x_mm: number;
    overflow_y_mm: number;
  } | null;
  tech_preview_png_base64: string;
  tech_preview_global_png_base64?: string;
  sequence?: Record<string, number | string | null | unknown>;
  sequence_validation?: { ok: boolean; errors: string[]; warnings: string[] };
  sequence_checksum?: string;
  simulation?: {
    ok: boolean;
    checksum: string;
    metrics: Record<string, unknown>;
    warnings: string[];
    errors: string[];
    timeline: Record<string, unknown>;
  };
  final_preview_png_base64?: string;
  final_preview_debug_png_base64?: string;
}

export interface OpcoesProcessamento {
  removeBackground?: boolean | null;
  targetColors?: number | null;
  simplification?: "auto" | "leve" | "recomendada" | "forte";
}

export class EngineIndisponivelError extends Error {}
export class EngineRejeitouError extends Error {}

/** Chama o motor Python. `bytes` sao os bytes crus da imagem (original). */
export async function processarNoEngine(
  bytes: ArrayBuffer | Uint8Array,
  filename: string,
  mime: string,
  opts: OpcoesProcessamento = {},
): Promise<ResultadoEngine> {
  const form = new FormData();
  const view = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  form.append("file", new Blob([view], { type: mime }), filename);
  form.append(
    "remove_background",
    opts.removeBackground == null ? "auto" : String(opts.removeBackground),
  );
  form.append(
    "target_colors",
    opts.targetColors == null ? "auto" : String(opts.targetColors),
  );
  form.append("simplification", opts.simplification ?? "auto");

  let resp: Response;
  try {
    resp = await fetch(`${ENGINE_URL}/process`, {
      method: "POST",
      body: form,
      signal: AbortSignal.timeout(45_000),
    });
  } catch (e) {
    throw new EngineIndisponivelError(
      "O processamento de imagem esta indisponivel no momento.",
    );
  }

  if (!resp.ok) {
    let detalhe = "Nao conseguimos processar esta imagem.";
    try {
      const j = (await resp.json()) as { detail?: string };
      if (j.detail) detalhe = j.detail;
    } catch {
      /* corpo nao-JSON */
    }
    if (resp.status >= 500) throw new EngineIndisponivelError(detalhe);
    throw new EngineRejeitouError(detalhe);
  }

  return (await resp.json()) as ResultadoEngine;
}

/** Fase 4: ProcessedArtwork + tamanho fisico -> EmbroideryPattern (representacao interna). */
export async function construirPatternNoEngine(
  processedArtwork: ProcessedArtwork,
  opts: OpcoesPattern,
): Promise<ResultadoPattern> {
  let resp: Response;
  try {
    resp = await fetch(`${ENGINE_URL}/build-pattern`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        processed_artwork: processedArtwork,
        width_mm: opts.widthMm,
        height_mm: opts.heightMm,
        fabric: opts.fabric ?? null,
        art_type: opts.artType ?? null,
        style: opts.style ?? null,
        fabric_preset: opts.fabricPreset ?? null,
        preset_version: opts.presetVersion ?? null,
        processed_checksum: opts.processedChecksum ?? null,
        hoop_mm: opts.hoopMm ?? null,
      }),
      signal: AbortSignal.timeout(60_000),
    });
  } catch {
    throw new EngineIndisponivelError(
      "A preparacao do bordado esta indisponivel no momento.",
    );
  }
  if (!resp.ok) {
    let detalhe = "Nao conseguimos preparar esta arte para bordado.";
    try {
      const j = (await resp.json()) as { detail?: string };
      if (j.detail) detalhe = j.detail;
    } catch {
      /* ignore */
    }
    if (resp.status >= 500) throw new EngineIndisponivelError(detalhe);
    throw new EngineRejeitouError(detalhe);
  }
  return (await resp.json()) as ResultadoPattern;
}

export interface ResultadoExportDst {
  ok: boolean;
  format: string;
  filename: string;
  byte_length: number;
  exporter_version: string;
  exporter_dst_version: string;
  source_pattern_checksum: string;
  export_checksum: string;
  stitch_count: number;
  jump_count: number;
  color_change_count: number;
  trim_count: number;
  bounds_mm: number[];
  max_quantization_error_mm: number;
  max_export_deviation_mm: number;
  warnings: string[];
  errors: string[];
  validation: Record<string, unknown>;
  metadata: Record<string, unknown>;
  bytes_base64?: string;
  detail?: string;
}

export type FormatoMaquina = "dst" | "pes" | "jef";

/** Fase 11-12: pattern.global_commands -> arquivo .dst/.pes/.jef. Tradutor, nao digitizador. */
export async function exportarFormatoNoEngine(
  formato: FormatoMaquina,
  pattern: Record<string, unknown>,
  opts: { designName: string; centerDesign?: boolean; strictValidation?: boolean },
): Promise<ResultadoExportDst> {
  let resp: Response;
  try {
    resp = await fetch(`${ENGINE_URL}/export/${formato}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        pattern,
        design_name: opts.designName,
        center_design: opts.centerDesign ?? true,
        strict_validation: opts.strictValidation ?? true,
      }),
      signal: AbortSignal.timeout(60_000),
    });
  } catch {
    throw new EngineIndisponivelError("A exportacao esta indisponivel no momento.");
  }
  if (!resp.ok) {
    let detalhe = "Nao conseguimos gerar o arquivo da maquina.";
    try {
      const j = (await resp.json()) as { detail?: string };
      if (j.detail) detalhe = j.detail;
    } catch {
      /* ignore */
    }
    if (resp.status >= 500) throw new EngineIndisponivelError(detalhe);
    throw new EngineRejeitouError(detalhe);
  }
  return (await resp.json()) as ResultadoExportDst;
}

/** @deprecated use exportarFormatoNoEngine("dst", ...) */
export async function exportarDstNoEngine(
  pattern: Record<string, unknown>,
  opts: { designName: string; centerDesign?: boolean; strictValidation?: boolean },
): Promise<ResultadoExportDst> {
  let resp: Response;
  try {
    resp = await fetch(`${ENGINE_URL}/export/dst`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        pattern,
        design_name: opts.designName,
        center_design: opts.centerDesign ?? true,
        strict_validation: opts.strictValidation ?? true,
      }),
      signal: AbortSignal.timeout(60_000),
    });
  } catch {
    throw new EngineIndisponivelError("A exportacao esta indisponivel no momento.");
  }
  if (!resp.ok) {
    let detalhe = "Nao conseguimos gerar o arquivo da maquina.";
    try {
      const j = (await resp.json()) as { detail?: string };
      if (j.detail) detalhe = j.detail;
    } catch {
      /* ignore */
    }
    if (resp.status >= 500) throw new EngineIndisponivelError(detalhe);
    throw new EngineRejeitouError(detalhe);
  }
  return (await resp.json()) as ResultadoExportDst;
}

export async function engineSaudavel(): Promise<boolean> {
  try {
    const r = await fetch(`${ENGINE_URL}/health`, {
      signal: AbortSignal.timeout(3000),
    });
    return r.ok;
  } catch {
    return false;
  }
}
