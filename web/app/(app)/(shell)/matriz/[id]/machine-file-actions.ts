"use server";

import { createClient } from "@/lib/supabase/server";
import {
  EngineIndisponivelError,
  EngineRejeitouError,
  exportarFormatoNoEngine,
  type FormatoMaquina,
} from "@/lib/engine";

export type ResultadoMaquina =
  | {
      ok: true;
      url: string;
      filename: string;
      formato: FormatoMaquina;
      byteLength: number;
      checksum: string;
    }
  | { ok: false; erro: string };

const FORMATOS: FormatoMaquina[] = ["dst", "pes", "jef"];

function habilitado(): boolean {
  return process.env.ENABLE_MACHINE_FILE_DOWNLOAD === "true";
}

/**
 * Fase 12 — gera o arquivo da maquina (DST/PES/JEF) a partir do pattern salvo.
 * Formato = `projects.format`. Gated por ENABLE_MACHINE_FILE_DOWNLOAD.
 */
export async function gerarArquivoMaquina(projectId: string): Promise<ResultadoMaquina> {
  if (!habilitado()) {
    return { ok: false, erro: "Download do arquivo da maquina ainda nao esta liberado." };
  }

  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) return { ok: false, erro: "Sessao expirada." };

  const { data: proj } = await supabase
    .from("projects")
    .select(
      "id, name, user_id, width_mm, height_mm, pattern_path, pattern_status, pattern_metadata, format",
    )
    .eq("id", projectId)
    .maybeSingle();
  if (!proj || proj.user_id !== user.id) return { ok: false, erro: "Matriz nao encontrada." };
  if (proj.pattern_status !== "pronto" || !proj.pattern_path) {
    return { ok: false, erro: "A matriz ainda nao esta preparada." };
  }

  const fmt = String(proj.format ?? "dst").toLowerCase() as FormatoMaquina;
  if (!FORMATOS.includes(fmt)) {
    return { ok: false, erro: "O formato da sua maquina ainda nao e suportado." };
  }

  const base = `${user.id}/${projectId}`;
  const { data: blob, error: dlErr } = await supabase.storage
    .from("patterns")
    .download(`${base}/pattern-v1.json`);
  if (dlErr || !blob) return { ok: false, erro: "Nao foi possivel ler a matriz." };

  let pattern: Record<string, unknown>;
  try {
    pattern = JSON.parse(await blob.text());
  } catch {
    return { ok: false, erro: "Matriz corrompida." };
  }

  try {
    const res = await exportarFormatoNoEngine(fmt, pattern, {
      designName: proj.name ?? "matriz",
      centerDesign: true,
      strictValidation: true,
    });
    if (!res.ok || !res.bytes_base64) {
      return { ok: false, erro: "Nao conseguimos gerar o arquivo para sua maquina." };
    }

    const bytes = Buffer.from(res.bytes_base64, "base64");
    const path = `${base}/matriz-v1.${fmt}`;
    const up = await supabase.storage
      .from("patterns")
      .upload(path, bytes, { contentType: "application/octet-stream", upsert: true });
    if (up.error) return { ok: false, erro: "Falha ao salvar o arquivo." };

    const prevMeta =
      proj.pattern_metadata && typeof proj.pattern_metadata === "object"
        ? (proj.pattern_metadata as Record<string, unknown>)
        : {};
    const novoMeta: Record<string, unknown> = { ...prevMeta };
    novoMeta[`${fmt}_path`] = path;
    novoMeta[`${fmt}_export_checksum`] = res.export_checksum;
    novoMeta[`${fmt}_exporter_version`] =
      (res as unknown as Record<string, unknown>)[`exporter_${fmt}_version`] ??
      res.exporter_version;
    novoMeta[`${fmt}_byte_length`] = res.byte_length;
    novoMeta[`${fmt}_validation`] = {
      ok: res.ok,
      warnings: res.warnings,
      errors: res.errors,
    };
    novoMeta[`${fmt}_created_at`] = new Date().toISOString();
    await supabase
      .from("projects")
      .update({
        pattern_metadata: JSON.parse(JSON.stringify(novoMeta)),
      })
      .eq("id", projectId);

    const signed = await supabase.storage
      .from("patterns")
      .createSignedUrl(path, 600, { download: res.filename });
    if (!signed.data?.signedUrl) return { ok: false, erro: "Falha ao liberar o download." };

    return {
      ok: true,
      url: signed.data.signedUrl,
      filename: res.filename,
      formato: fmt,
      byteLength: res.byte_length,
      checksum: res.export_checksum,
    };
  } catch (e) {
    const msg =
      e instanceof EngineRejeitouError || e instanceof EngineIndisponivelError
        ? e.message
        : "Falha ao gerar o arquivo da maquina.";
    return { ok: false, erro: msg };
  }
}
