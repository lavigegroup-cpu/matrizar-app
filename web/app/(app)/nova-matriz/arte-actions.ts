"use server";

import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import {
  EngineIndisponivelError,
  construirPatternNoEngine,
  processarNoEngine,
  type OpcoesProcessamento,
  type ResultadoEngine,
} from "@/lib/engine";
import type { ResumoArte } from "@/lib/arte-types";
import { bastidorParaMm, patternCacheKey } from "@/lib/pattern-cache";
import type { Formato } from "@/lib/types";

const MAX_BYTES = 10 * 1024 * 1024;
const MIME_OK: Record<string, string> = {
  "image/png": "png",
  "image/jpeg": "jpg",
  "image/webp": "webp",
};
const EXT_OK = new Set(["png", "jpg", "jpeg", "webp"]);

async function usuario() {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/entrar");
  return { supabase, user };
}

async function projetoDoDono(projectId: string) {
  const { supabase, user } = await usuario();
  const { data } = await supabase
    .from("projects")
    .select("id, user_id, original_image_path")
    .eq("id", projectId)
    .maybeSingle();
  if (!data || data.user_id !== user.id) {
    return { supabase, user, projeto: null as null };
  }
  return { supabase, user, projeto: data };
}

/** Cria (uma vez) o rascunho do projeto para termos um id antes do upload. */
export async function criarRascunho(formato: Formato): Promise<string> {
  const { supabase, user } = await usuario();
  const { data, error } = await supabase
    .from("projects")
    .insert({
      user_id: user.id,
      name: "Rascunho",
      format: formato,
      width_mm: 100,
      height_mm: 73,
      status: "rascunho",
      processing_status: "pendente",
    })
    .select("id")
    .single();
  if (error || !data) throw new Error("Não foi possível iniciar o projeto.");
  return data.id;
}

async function urlAssinada(
  supabase: Awaited<ReturnType<typeof usuario>>["supabase"],
  bucket: string,
  path: string | null | undefined,
): Promise<string | null> {
  if (!path) return null;
  const { data } = await supabase.storage.from(bucket).createSignedUrl(path, 3600);
  return data?.signedUrl ?? null;
}

async function salvarResultado(
  supabase: Awaited<ReturnType<typeof usuario>>["supabase"],
  userId: string,
  projectId: string,
  r: ResultadoEngine,
): Promise<void> {
  const base = `${userId}/${projectId}`;
  const bin = (b64: string) => Buffer.from(b64, "base64");

  const artworkJson = JSON.stringify(r.processed_artwork);
  await Promise.all([
    supabase.storage
      .from("previews")
      .upload(`${base}/processed.png`, bin(r.processed.png_base64), {
        contentType: "image/png",
        upsert: true,
      }),
    supabase.storage
      .from("previews")
      .upload(`${base}/preview.png`, bin(r.preview.png_base64), {
        contentType: "image/png",
        upsert: true,
      }),
    supabase.storage
      .from("previews")
      .upload(`${base}/regions.png`, bin(r.regions_preview.png_base64), {
        contentType: "image/png",
        upsert: true,
      }),
    // ProcessedArtwork (Fase 4): entrada do /build-pattern, sem reprocessar imagem
    supabase.storage
      .from("previews")
      .upload(`${base}/artwork.json`, Buffer.from(artworkJson, "utf-8"), {
        contentType: "application/json",
        upsert: true,
      }),
  ]);

  await supabase
    .from("projects")
    .update({
      processed_image_path: `${base}/processed.png`,
      preview_image_path: `${base}/preview.png`,
      original_width: r.analysis.original_width,
      original_height: r.analysis.original_height,
      processed_width: r.processed.width,
      processed_height: r.processed.height,
      detected_colors: r.detected_colors,
      selected_palette: r.palette,
      complexity: r.complexity,
      background_removed: r.background_removed,
      simplification_level: r.simplification_level,
      processing_engine_version: r.engine_version,
      input_checksum: r.input_checksum,
      processing_metadata: {
        ...r.processing_metadata,
        recommended_colors: r.recommended_colors,
        suggested_palette_sizes: r.suggested_palette_sizes,
        small_regions_removed: r.small_regions_removed,
        n_regioes: r.regions.length,
      },
      processing_status: "pronto",
    })
    .eq("id", projectId);
}

function resumo(
  projectId: string,
  r: ResultadoEngine,
  originalUrl: string | null,
  processedUrl: string | null,
): ResumoArte {
  return {
    ok: true,
    projectId,
    complexity: r.complexity,
    detectedColors: r.detected_colors,
    selectedColors: r.selected_colors,
    recommendedColors: r.recommended_colors,
    suggestedSizes: r.suggested_palette_sizes,
    backgroundRemoved: r.background_removed,
    simplification: r.simplification_level,
    regions: r.regions.length,
    artworkAspectRatio:
      r.artwork_bbox_aspect_ratio ??
      r.processed_artwork?.artwork_bbox_aspect_ratio ??
      null,
    originalUrl,
    processedUrl,
  };
}

/** Upload real + 1o processamento. */
export async function enviarArte(
  projectId: string,
  formData: FormData,
): Promise<ResumoArte> {
  const { supabase, user, projeto } = await projetoDoDono(projectId);
  if (!projeto) return { ok: false, projectId, erro: "Projeto não encontrado." };

  const file = formData.get("file");
  if (!(file instanceof File)) {
    return { ok: false, projectId, erro: "Selecione uma imagem." };
  }
  const ext = MIME_OK[file.type];
  const nomeExt = (file.name.split(".").pop() ?? "").toLowerCase();
  if (!ext || !EXT_OK.has(nomeExt)) {
    return { ok: false, projectId, erro: "Envie um arquivo PNG, JPG ou WEBP." };
  }
  if (file.size > MAX_BYTES) {
    return { ok: false, projectId, erro: "A imagem passa de 10 MB. Envie uma menor." };
  }
  if (file.size < 64) {
    return { ok: false, projectId, erro: "Esse arquivo não parece uma imagem válida." };
  }

  const bytes = new Uint8Array(await file.arrayBuffer());
  const originalPath = `${user.id}/${projectId}/original.${ext}`;

  const up = await supabase.storage
    .from("artes")
    .upload(originalPath, bytes, { contentType: file.type, upsert: true });
  if (up.error) {
    return { ok: false, projectId, erro: "Não conseguimos salvar a sua imagem." };
  }

  await supabase
    .from("projects")
    .update({ original_image_path: originalPath, processing_status: "processando" })
    .eq("id", projectId);
  const { data: job } = await supabase
    .from("jobs")
    .insert({
      project_id: projectId,
      user_id: user.id,
      type: "process_image",
      status: "running",
      progress_step: "Preparando sua imagem",
    })
    .select("id")
    .single();

  try {
    const r = await processarNoEngine(bytes, `original.${ext}`, file.type, {});
    await salvarResultado(supabase, user.id, projectId, r);
    if (job) {
      await supabase
        .from("jobs")
        .update({ status: "done", progress_step: "Finalizando", progress_pct: 100 })
        .eq("id", job.id);
    }
    const [oUrl, pUrl] = await Promise.all([
      urlAssinada(supabase, "artes", originalPath),
      urlAssinada(supabase, "previews", `${user.id}/${projectId}/preview.png`),
    ]);
    return resumo(projectId, r, oUrl, pUrl);
  } catch (e) {
    const msg =
      e instanceof EngineIndisponivelError
        ? "O preparo de imagem está fora do ar por instantes. Tente de novo em alguns minutos."
        : "Não conseguimos preparar essa arte. Tente uma imagem com fundo mais limpo ou menos detalhes.";
    await supabase
      .from("projects")
      .update({ processing_status: "erro" })
      .eq("id", projectId);
    if (job) {
      await supabase
        .from("jobs")
        .update({ status: "error", error_code: String(e) })
        .eq("id", job.id);
    }
    return { ok: false, projectId, erro: msg };
  }
}

/** Reprocessa a partir do ORIGINAL ja salvo (usada ao ajustar fundo/cores/simplificacao). */
export async function reprocessarArte(
  projectId: string,
  opts: OpcoesProcessamento,
): Promise<ResumoArte> {
  const { supabase, user, projeto } = await projetoDoDono(projectId);
  if (!projeto?.original_image_path) {
    return { ok: false, projectId, erro: "Envie a imagem primeiro." };
  }

  const dl = await supabase.storage
    .from("artes")
    .download(projeto.original_image_path);
  if (dl.error || !dl.data) {
    return { ok: false, projectId, erro: "Não encontramos a imagem original." };
  }
  const bytes = new Uint8Array(await dl.data.arrayBuffer());
  const ext = projeto.original_image_path.split(".").pop() ?? "png";
  const mime = ext === "png" ? "image/png" : ext === "webp" ? "image/webp" : "image/jpeg";

  await supabase
    .from("projects")
    .update({ processing_status: "processando" })
    .eq("id", projectId);

  try {
    const r = await processarNoEngine(bytes, `original.${ext}`, mime, opts);
    await salvarResultado(supabase, user.id, projectId, r);
    // arte mudou -> pattern anterior fica invalido
    await supabase
      .from("projects")
      .update({ pattern_checksum: null, pattern_status: "pendente" })
      .eq("id", projectId);
    const [oUrl, pUrl] = await Promise.all([
      urlAssinada(supabase, "artes", projeto.original_image_path),
      urlAssinada(supabase, "previews", `${user.id}/${projectId}/preview.png`),
    ]);
    return resumo(projectId, r, oUrl, pUrl);
  } catch (e) {
    const msg =
      e instanceof EngineIndisponivelError
        ? "O preparo de imagem está fora do ar por instantes. Tente de novo em alguns minutos."
        : "Não conseguimos refazer o preparo dessa arte. Tente ajustar uma coisa de cada vez.";
    await supabase
      .from("projects")
      .update({ processing_status: "erro" })
      .eq("id", projectId);
    return { ok: false, projectId, erro: msg };
  }
}

export interface ResumoPattern {
  ok: boolean;
  erro?: string;
  cached: boolean;
  objectCount?: number;
  runningStitchCount?: number;
  warningCount?: number;
  hoopFits?: boolean | null;
}

/**
 * Fase 4: constroi o EmbroideryPattern a partir da arte processada + tamanho fisico.
 * Chamado no fim do wizard. Se so mudou tecido/tamanho, NAO reprocessa a imagem —
 * reusa `previews/<uid>/<pid>/artwork.json`. Cache por chave (arte+dims+tecido+estilo).
 */
export async function gerarPattern(projectId: string): Promise<ResumoPattern> {
  const { supabase, user } = await usuario();

  const { data: proj } = await supabase
    .from("projects")
    .select(
      "user_id, width_mm, height_mm, fabric_id, style, art_type, input_checksum, hoop_label, pattern_checksum, pattern_path, processing_status",
    )
    .eq("id", projectId)
    .maybeSingle();
  if (!proj || proj.user_id !== user.id) {
    return { ok: false, cached: false, erro: "Projeto não encontrado." };
  }

  const widthMm = Number(proj.width_mm);
  const heightMm = Number(proj.height_mm);
  const chave = patternCacheKey({
    processedChecksum: proj.input_checksum,
    widthMm,
    heightMm,
    fabric: proj.fabric_id,
    style: proj.style,
    presetVersion: null,
  });
  if (proj.pattern_checksum === chave && proj.pattern_path) {
    return { ok: true, cached: true };
  }

  const dl = await supabase.storage
    .from("previews")
    .download(`${user.id}/${projectId}/artwork.json`);
  if (dl.error || !dl.data) {
    await supabase
      .from("projects")
      .update({ pattern_status: "erro" })
      .eq("id", projectId);
    return { ok: false, cached: false, erro: "Arte preparada não encontrada." };
  }
  const artwork = JSON.parse(await dl.data.text());

  // preset de tecido (opcional) — passa a linha do banco para o motor
  let fabricPreset: Record<string, unknown> | null = null;
  if (proj.fabric_id) {
    const { data: fp } = await supabase
      .from("fabric_presets")
      .select(
        "fabric_id, stitch_type, density_min, density_max, underlay_type, pull_compensation_mm, min_feature_mm, min_stitch_mm, max_stitch_mm",
      )
      .eq("fabric_id", proj.fabric_id)
      .eq("active", true)
      .order("stitch_type")
      .limit(1)
      .maybeSingle();
    fabricPreset = fp ?? null;
  }

  await supabase
    .from("projects")
    .update({ pattern_status: "processando" })
    .eq("id", projectId);

  try {
    const res = await construirPatternNoEngine(artwork, {
      widthMm,
      heightMm,
      fabric: proj.fabric_id,
      artType: proj.art_type,
      style: proj.style,
      fabricPreset,
      processedChecksum: proj.input_checksum,
      hoopMm: bastidorParaMm(proj.hoop_label),
    });

    const base = `${user.id}/${projectId}`;
    await Promise.all([
      supabase.storage.from("patterns").upload(
        `${base}/pattern-v1.json`,
        Buffer.from(JSON.stringify(res.pattern), "utf-8"),
        { contentType: "application/json", upsert: true },
      ),
      supabase.storage.from("patterns").upload(
        `${base}/tech-preview.png`,
        Buffer.from(res.tech_preview_png_base64, "base64"),
        { contentType: "image/png", upsert: true },
      ),
      res.tech_preview_global_png_base64
        ? supabase.storage.from("patterns").upload(
            `${base}/tech-preview-global.png`,
            Buffer.from(res.tech_preview_global_png_base64, "base64"),
            { contentType: "image/png", upsert: true },
          )
        : Promise.resolve(null),
      res.final_preview_png_base64
        ? supabase.storage.from("patterns").upload(
            `${base}/final-preview-v1.png`,
            Buffer.from(res.final_preview_png_base64, "base64"),
            { contentType: "image/png", upsert: true },
          )
        : Promise.resolve(null),
      res.final_preview_debug_png_base64
        ? supabase.storage.from("patterns").upload(
            `${base}/final-preview-debug-v1.png`,
            Buffer.from(res.final_preview_debug_png_base64, "base64"),
            { contentType: "image/png", upsert: true },
          )
        : Promise.resolve(null),
      res.simulation?.timeline
        ? supabase.storage.from("patterns").upload(
            `${base}/simulation-timeline-v1.json`,
            Buffer.from(JSON.stringify(res.simulation.timeline), "utf-8"),
            { contentType: "application/json", upsert: true },
          )
        : Promise.resolve(null),
    ]);

    const m = res.metrics;
    await supabase
      .from("projects")
      .update({
        pattern_path: `${base}/pattern-v1.json`,
        embroidery_engine_version: res.embroidery_engine_version,
        pattern_checksum: chave,
        pattern_status: "pronto",
        pattern_metadata: {
          ...m,
          validation_ok: res.validation.ok,
          validation_warnings: res.validation.warnings.length,
          sequence_validation_ok: res.sequence_validation?.ok ?? null,
          simulation_ok: res.simulation?.ok ?? null,
          simulation_checksum: res.simulation?.checksum ?? null,
          hoop: res.hoop,
        },
        // agora ha uma sequencia global — contagem total de pontos (top + underlay)
        stitch_count: Number(m.total_stitch_count ?? m.running_stitch_count ?? 0),
        // tempo estimado pela simulacao (perfil UNVERIFIED_DEFAULT)
        estimated_time_seconds: Math.round(
          Number(m.estimated_machine_time_seconds ?? 0),
        ),
      })
      .eq("id", projectId);

    return {
      ok: true,
      cached: false,
      objectCount: Number(m.object_count ?? 0),
      runningStitchCount: Number(m.running_stitch_count ?? 0),
      warningCount: Number(m.warning_count ?? 0),
      hoopFits: res.hoop?.fits ?? null,
    };
  } catch (e) {
    const msg =
      e instanceof EngineIndisponivelError
        ? "O preparo de imagem está fora do ar por instantes. Tente de novo em alguns minutos."
        : "Essa arte tem traços que ainda não bordamos bem sozinhos. Tente uma versão mais simples do desenho.";
    await supabase
      .from("projects")
      .update({ pattern_status: "erro" })
      .eq("id", projectId);
    return { ok: false, cached: false, erro: msg };
  }
}
