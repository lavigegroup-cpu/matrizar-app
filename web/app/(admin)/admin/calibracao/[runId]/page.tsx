import Link from "next/link";
import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { AmostraForm } from "./AmostraForm";
import { urlKit } from "../actions";

export const dynamic = "force-dynamic";

export default async function RunPage({ params }: { params: { runId: string } }) {
  const supabase = createClient();
  const { data: run } = await supabase
    .from("calibration_runs")
    .select("*")
    .eq("id", params.runId)
    .maybeSingle();
  if (!run) notFound();

  const { data: samples } = await supabase
    .from("calibration_samples")
    .select("*")
    .eq("run_id", params.runId)
    .order("test_id");

  const kitUrl = await urlKit(params.runId);
  const m = (run.machine ?? {}) as { brand?: string; model?: string };
  const lista = samples ?? [];
  const avaliadas = lista.filter((s) => s.approval).length;
  const aprovadas = lista.filter((s) => s.approval === "APROVADO").length;

  return (
    <div className="space-y-5">
      <Link href="/admin/calibracao" className="text-sm text-terracota underline">
        ← calibrações
      </Link>
      <h1 className="text-2xl font-semibold">
        {run.fabric} · {String(run.format).toUpperCase()} ·{" "}
        {[m.brand, m.model].filter(Boolean).join(" ")}
      </h1>
      <p className="text-sm text-ink-muted">
        {run.calibration_version} · {run.engine_version} · {run.exporter_version} · linha{" "}
        {run.thread} · agulha {run.needle} · estabilizador {run.stabilizer}
        {run.environment_notes ? ` · ${run.environment_notes}` : ""}
      </p>
      <p className="text-sm">
        {lista.length} amostras · {avaliadas} avaliadas · {aprovadas} aprovadas ·{" "}
        checksum <span className="font-mono text-xs">{run.kit_checksum?.slice(0, 16)}</span>
      </p>

      {kitUrl ? (
        <a
          href={kitUrl}
          className="inline-block rounded-xl bg-terracota px-4 py-2 text-sm font-medium text-white"
        >
          Baixar kit .zip (arquivos + previews + manifest + ficha)
        </a>
      ) : (
        <p className="text-sm text-ink-muted">Kit ainda não disponível.</p>
      )}

      <div className="rounded-xl bg-terracota-soft/40 p-3 text-sm text-terracota-dark">
        Borde cada amostra, fotografe, meça quando pedido e preencha a avaliação abaixo.
        Nenhum preset será alterado — os resultados alimentam a Fase 13B.
        Um defeito pode vir de agulha/linha/tensão/estabilizador/bastidor/máquina/velocidade,
        não só do algoritmo.
      </div>

      <div className="space-y-2">
        {lista.map((s) => (
          <AmostraForm
            key={s.id}
            runId={params.runId}
            sample={{
              id: s.id,
              test_id: s.test_id,
              group_id: s.group_id,
              stitch_type: s.stitch_type,
              planned_width_mm: s.planned_width_mm,
              planned_height_mm: s.planned_height_mm,
              measured_width_mm: s.measured_width_mm,
              measured_height_mm: s.measured_height_mm,
              result_scores:
                s.result_scores && typeof s.result_scores === "object"
                  ? (s.result_scores as Record<string, number>)
                  : null,
              defects: s.defects ?? [],
              approval: s.approval,
              notes: s.notes,
              photos: s.photos ?? [],
            }}
          />
        ))}
      </div>
    </div>
  );
}
