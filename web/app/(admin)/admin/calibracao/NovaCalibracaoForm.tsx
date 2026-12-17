"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { criarCalibracao } from "./actions";

const FABRICS = ["algodao", "toalha", "malha", "jeans", "moletom", "feltro", "bone", "delicado"];
const FORMATS = ["dst", "pes", "jef"] as const;

export function NovaCalibracaoForm() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [f, setF] = useState({
    fabric: "algodao",
    format: "pes" as (typeof FORMATS)[number],
    machine_brand: "Brother",
    machine_model: "PE900",
    thread: "poliester 40wt",
    needle: "75/11",
    stabilizer: "destacavel medio",
    environment_notes: "",
  });

  async function submit() {
    setBusy(true);
    setErro(null);
    const r = await criarCalibracao(f);
    setBusy(false);
    if (r.ok) router.push(`/admin/calibracao/${r.runId}`);
    else setErro(r.erro);
  }

  const inp = "rounded-lg border border-line px-2 py-1 text-sm w-full";
  return (
    <div className="space-y-3 rounded-xl border border-line bg-white p-4">
      <h2 className="text-lg font-medium">Nova calibração</h2>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
        <label className="text-xs text-ink-muted">Tecido
          <select className={inp} value={f.fabric}
            onChange={(e) => setF({ ...f, fabric: e.target.value })}>
            {FABRICS.map((x) => <option key={x}>{x}</option>)}
          </select>
        </label>
        <label className="text-xs text-ink-muted">Formato
          <select className={inp} value={f.format}
            onChange={(e) => setF({ ...f, format: e.target.value as (typeof FORMATS)[number] })}>
            {FORMATS.map((x) => <option key={x}>{x}</option>)}
          </select>
        </label>
        <label className="text-xs text-ink-muted">Marca
          <input className={inp} value={f.machine_brand}
            onChange={(e) => setF({ ...f, machine_brand: e.target.value })} />
        </label>
        <label className="text-xs text-ink-muted">Modelo
          <input className={inp} value={f.machine_model}
            onChange={(e) => setF({ ...f, machine_model: e.target.value })} />
        </label>
        <label className="text-xs text-ink-muted">Linha
          <input className={inp} value={f.thread}
            onChange={(e) => setF({ ...f, thread: e.target.value })} />
        </label>
        <label className="text-xs text-ink-muted">Agulha
          <input className={inp} value={f.needle}
            onChange={(e) => setF({ ...f, needle: e.target.value })} />
        </label>
        <label className="text-xs text-ink-muted">Estabilizador
          <input className={inp} value={f.stabilizer}
            onChange={(e) => setF({ ...f, stabilizer: e.target.value })} />
        </label>
        <label className="col-span-2 text-xs text-ink-muted md:col-span-3">Observações de ambiente
          <input className={inp} value={f.environment_notes}
            onChange={(e) => setF({ ...f, environment_notes: e.target.value })} />
        </label>
      </div>
      <button type="button" onClick={submit} disabled={busy}
        className="rounded-xl bg-terracota px-4 py-2 text-sm font-medium text-white disabled:opacity-60">
        {busy ? "Gerando kit…" : "Gerar kit"}
      </button>
      {erro ? <p className="text-sm text-terracota-dark">{erro}</p> : null}
    </div>
  );
}
