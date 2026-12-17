import Link from "next/link";
import { createClient } from "@/lib/supabase/server";
import { NovaCalibracaoForm } from "./NovaCalibracaoForm";

export const dynamic = "force-dynamic";

export default async function CalibracaoPage() {
  const supabase = createClient();
  const { data: runs } = await supabase
    .from("calibration_runs")
    .select(
      "id, fabric, format, machine, calibration_version, engine_version, sample_count, status, started_at",
    )
    .order("started_at", { ascending: false });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Calibração física</h1>
      <p className="text-sm text-ink-muted">
        Gera um Kit de Calibração (geometrias técnicas → pattern → arquivo de máquina)
        com os presets atuais (baseline). Nenhum preset é alterado aqui.
      </p>

      <NovaCalibracaoForm />

      <div className="rounded-xl border border-line bg-white">
        <table className="w-full text-left text-sm">
          <thead className="text-xs text-ink-muted">
            <tr>
              <th className="p-2">Início</th>
              <th className="p-2">Tecido</th>
              <th className="p-2">Formato</th>
              <th className="p-2">Máquina</th>
              <th className="p-2">Amostras</th>
              <th className="p-2">Engine</th>
              <th className="p-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {(runs ?? []).map((r) => {
              const m = (r.machine ?? {}) as { brand?: string; model?: string };
              return (
                <tr key={r.id} className="border-t border-line">
                  <td className="p-2">
                    <Link className="text-terracota underline" href={`/admin/calibracao/${r.id}`}>
                      {new Date(r.started_at).toLocaleString("pt-BR")}
                    </Link>
                  </td>
                  <td className="p-2">{r.fabric}</td>
                  <td className="p-2">{String(r.format).toUpperCase()}</td>
                  <td className="p-2">{[m.brand, m.model].filter(Boolean).join(" ")}</td>
                  <td className="p-2">{r.sample_count}</td>
                  <td className="p-2 text-xs">{r.engine_version}</td>
                  <td className="p-2">{r.status}</td>
                </tr>
              );
            })}
            {!runs?.length ? (
              <tr>
                <td className="p-3 text-ink-muted" colSpan={7}>
                  Nenhuma calibração ainda.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </div>
  );
}
