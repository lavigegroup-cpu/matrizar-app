"use server";

import { revalidatePath } from "next/cache";
import { createClient } from "@/lib/supabase/server";

const ENGINE_URL = process.env.ENGINE_URL ?? "http://localhost:8000";

const CRIT = ["COBERTURA", "ESTABILIDADE", "DEFINICAO", "DEFORMACAO", "ACABAMENTO"];

async function admin() {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) throw new Error("sem sessao");
  const { data: p } = await supabase
    .from("profiles")
    .select("is_admin")
    .eq("id", user.id)
    .maybeSingle();
  if (!p?.is_admin) throw new Error("nao autorizado");
  return { supabase, user };
}

export type NovaCalibracao = {
  fabric: string;
  format: "dst" | "pes" | "jef";
  machine_brand: string;
  machine_model: string;
  thread: string;
  needle: string;
  stabilizer: string;
  environment_notes: string;
};

export async function criarCalibracao(input: NovaCalibracao) {
  const { supabase, user } = await admin();

  const resp = await fetch(`${ENGINE_URL}/calibration/kit`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      fabric: input.fabric,
      format: input.format,
      machine: { brand: input.machine_brand, model: input.machine_model },
      thread: input.thread,
      needle: input.needle,
      stabilizer: input.stabilizer,
      zip: true,
    }),
    signal: AbortSignal.timeout(120_000),
  });
  if (!resp.ok) return { ok: false as const, erro: "Engine falhou ao gerar o kit." };
  const kit = (await resp.json()) as {
    manifest: {
      calibration_version: string;
      engine_version: string;
      exporter_version: string;
      sample_count: number;
      checksum: string;
      samples: Array<Record<string, unknown>>;
    };
    zip_base64: string;
    samples: Array<Record<string, unknown>>;
  };

  const { data: run, error } = await supabase
    .from("calibration_runs")
    .insert({
      created_by: user.id,
      calibration_version: kit.manifest.calibration_version,
      engine_version: kit.manifest.engine_version,
      exporter_version: kit.manifest.exporter_version,
      fabric: input.fabric,
      format: input.format,
      machine: { brand: input.machine_brand, model: input.machine_model },
      thread: input.thread,
      needle: input.needle,
      stabilizer: input.stabilizer,
      environment_notes: input.environment_notes || null,
      manifest: kit.manifest as never,
      kit_checksum: kit.manifest.checksum,
      sample_count: kit.manifest.sample_count,
      status: "TESTING",
    })
    .select("id")
    .single();
  if (error || !run) return { ok: false as const, erro: "Falha ao salvar a calibração." };

  const zipPath = `${user.id}/calibration/${run.id}.zip`;
  await supabase.storage
    .from("patterns")
    .upload(zipPath, Buffer.from(kit.zip_base64, "base64"), {
      contentType: "application/zip",
      upsert: true,
    });
  const fichaPath = `${user.id}/calibration/${run.id}-ficha.html`;
  const fichaHtml =
    (kit as unknown as { ficha_html?: string }).ficha_html ?? "<p>ficha indisponivel</p>";
  await supabase.storage
    .from("patterns")
    .upload(fichaPath, Buffer.from(fichaHtml, "utf-8"), {
      contentType: "text/html",
      upsert: true,
    });
  await supabase.from("calibration_runs").update({ kit_path: zipPath }).eq("id", run.id);

  const rows = kit.samples.map((s) => ({
    run_id: run.id,
    test_id: String(s.test_id),
    group_id: String(s.group),
    stitch_type: String(s.stitch_type),
    pattern_id: (s.pattern_id as string) ?? null,
    pattern_checksum: (s.pattern_checksum as string) ?? null,
    export_checksum: (s.export_checksum as string) ?? null,
    parameters_snapshot: (s.settings_snapshot ?? {}) as never,
    planned_width_mm: (s.planned_width_mm as number) ?? null,
    planned_height_mm: (s.planned_height_mm as number) ?? null,
  }));
  await supabase.from("calibration_samples").insert(rows);

  revalidatePath("/admin/calibracao");
  return { ok: true as const, runId: run.id };
}

export async function salvarAmostra(input: {
  runId: string;
  sampleId: string;
  scores: Record<string, number>;
  defects: string[];
  measured_width_mm: number | null;
  measured_height_mm: number | null;
  approval: "APROVADO" | "PRECISA_AJUSTAR" | "REPROVADO" | null;
  notes: string;
}) {
  const { supabase } = await admin();
  const scores: Record<string, number> = {};
  for (const c of CRIT) {
    const v = input.scores[c];
    if (typeof v === "number" && v >= 1 && v <= 5) scores[c] = v;
  }
  const { error } = await supabase
    .from("calibration_samples")
    .update({
      result_scores: scores as never,
      defects: input.defects,
      measured_width_mm: input.measured_width_mm,
      measured_height_mm: input.measured_height_mm,
      approval: input.approval,
      notes: input.notes || null,
      updated_at: new Date().toISOString(),
    })
    .eq("id", input.sampleId)
    .eq("run_id", input.runId);
  if (error) return { ok: false as const, erro: error.message };
  revalidatePath(`/admin/calibracao/${input.runId}`);
  return { ok: true as const };
}

export async function anexarFoto(input: {
  runId: string;
  sampleId: string;
  testId: string;
  fileBase64: string;
  ext: string;
}) {
  const { supabase, user } = await admin();
  const path = `${user.id}/calibration/${input.runId}/${input.testId}-${Date.now()}.${input.ext}`;
  const up = await supabase.storage
    .from("patterns")
    .upload(path, Buffer.from(input.fileBase64, "base64"), {
      contentType: input.ext === "png" ? "image/png" : "image/jpeg",
      upsert: true,
    });
  if (up.error) return { ok: false as const, erro: up.error.message };
  const { data: cur } = await supabase
    .from("calibration_samples")
    .select("photos")
    .eq("id", input.sampleId)
    .maybeSingle();
  const photos = [...(cur?.photos ?? []), path];
  await supabase
    .from("calibration_samples")
    .update({ photos, updated_at: new Date().toISOString() })
    .eq("id", input.sampleId);
  revalidatePath(`/admin/calibracao/${input.runId}`);
  return { ok: true as const, path };
}

export async function urlKit(runId: string) {
  const { supabase } = await admin();
  const { data: run } = await supabase
    .from("calibration_runs")
    .select("kit_path")
    .eq("id", runId)
    .maybeSingle();
  if (!run?.kit_path) return null;
  const { data } = await supabase.storage
    .from("patterns")
    .createSignedUrl(run.kit_path, 600, { download: `${runId}.zip` });
  return data?.signedUrl ?? null;
}
