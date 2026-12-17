"use client";

import { useState } from "react";
import { anexarFoto, salvarAmostra } from "../actions";

const CRIT = ["COBERTURA", "ESTABILIDADE", "DEFINICAO", "DEFORMACAO", "ACABAMENTO"];
const DEFEITOS = [
  "FABRIC_PUCKERING", "POOR_COVERAGE", "EXCESSIVE_DENSITY", "THREAD_BREAK", "LOOPING",
  "SATIN_GAPS", "SATIN_TOO_TIGHT", "EDGE_MISALIGNMENT", "DETAIL_LOST", "HOLE_CLOSED",
  "STITCHES_VISIBLE", "UNDERLAY_VISIBLE", "EXCESSIVE_RIGIDITY", "SHAPE_DISTORTED",
  "TRAVEL_VISIBLE", "OTHER",
];

type Sample = {
  id: string;
  test_id: string;
  group_id: string;
  stitch_type: string;
  planned_width_mm: number | null;
  planned_height_mm: number | null;
  measured_width_mm: number | null;
  measured_height_mm: number | null;
  result_scores: Record<string, number> | null;
  defects: string[];
  approval: string | null;
  notes: string | null;
  photos: string[];
};

export function AmostraForm({ runId, sample }: { runId: string; sample: Sample }) {
  const [scores, setScores] = useState<Record<string, number>>(
    (sample.result_scores as Record<string, number>) ?? {},
  );
  const [defects, setDefects] = useState<string[]>(sample.defects ?? []);
  const [mw, setMw] = useState(sample.measured_width_mm?.toString() ?? "");
  const [mh, setMh] = useState(sample.measured_height_mm?.toString() ?? "");
  const [approval, setApproval] = useState(sample.approval ?? "");
  const [notes, setNotes] = useState(sample.notes ?? "");
  const [msg, setMsg] = useState("");
  const [nFotos, setNFotos] = useState(sample.photos?.length ?? 0);

  const wErr =
    sample.planned_width_mm && mw
      ? (((Number(mw) - sample.planned_width_mm) / sample.planned_width_mm) * 100).toFixed(1)
      : null;

  async function salvar() {
    setMsg("salvando…");
    const r = await salvarAmostra({
      runId,
      sampleId: sample.id,
      scores,
      defects,
      measured_width_mm: mw ? Number(mw) : null,
      measured_height_mm: mh ? Number(mh) : null,
      approval: (approval || null) as never,
      notes,
    });
    setMsg(r.ok ? "salvo ✓" : `erro: ${r.erro}`);
  }

  async function foto(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const buf = await file.arrayBuffer();
    const b64 = btoa(String.fromCharCode(...new Uint8Array(buf)));
    const ext = file.type.includes("png") ? "png" : "jpg";
    const r = await anexarFoto({ runId, sampleId: sample.id, testId: sample.test_id, fileBase64: b64, ext });
    if (r.ok) setNFotos((n) => n + 1);
  }

  return (
    <details className="rounded-xl border border-line bg-white p-3">
      <summary className="cursor-pointer text-sm font-medium">
        {sample.test_id} · {sample.group_id} · {sample.stitch_type}
        {sample.approval ? ` — ${sample.approval}` : ""}
      </summary>
      <div className="mt-3 space-y-3 text-sm">
        <table className="w-full">
          <tbody>
            {CRIT.map((c) => (
              <tr key={c}>
                <td className="py-1 text-ink-muted">{c}</td>
                {[1, 2, 3, 4, 5].map((n) => (
                  <td key={n} className="py-1">
                    <label className="mr-1">
                      <input
                        type="radio"
                        name={`${sample.id}-${c}`}
                        checked={scores[c] === n}
                        onChange={() => setScores({ ...scores, [c]: n })}
                      />{" "}
                      {n}
                    </label>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>

        <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
          {DEFEITOS.map((d) => (
            <label key={d}>
              <input
                type="checkbox"
                checked={defects.includes(d)}
                onChange={(e) =>
                  setDefects(
                    e.target.checked ? [...defects, d] : defects.filter((x) => x !== d),
                  )
                }
              />{" "}
              {d}
            </label>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          <span>
            Larg. planejada {sample.planned_width_mm ?? "—"} mm · medida{" "}
            <input
              className="w-16 rounded border border-line px-1"
              value={mw}
              onChange={(e) => setMw(e.target.value)}
            />{" "}
            mm {wErr ? `(${wErr}%)` : ""}
          </span>
          <span>
            Alt. planejada {sample.planned_height_mm ?? "—"} mm · medida{" "}
            <input
              className="w-16 rounded border border-line px-1"
              value={mh}
              onChange={(e) => setMh(e.target.value)}
            />{" "}
            mm
          </span>
        </div>

        <div className="flex items-center gap-3 text-sm">
          <select
            className="rounded-lg border border-line px-2 py-1"
            value={approval}
            onChange={(e) => setApproval(e.target.value)}
          >
            <option value="">— resultado —</option>
            <option value="APROVADO">APROVADO</option>
            <option value="PRECISA_AJUSTAR">PRECISA AJUSTAR</option>
            <option value="REPROVADO">REPROVADO</option>
          </select>
          <label className="text-xs">
            foto: <input type="file" accept="image/*" onChange={foto} />
          </label>
          <span className="text-xs text-ink-muted">{nFotos} foto(s)</span>
        </div>

        <textarea
          className="w-full rounded-lg border border-line p-2 text-sm"
          rows={2}
          placeholder="Observações / comentário"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />

        <button
          type="button"
          onClick={salvar}
          className="rounded-xl bg-sage px-4 py-2 text-sm font-medium text-white"
        >
          Salvar amostra
        </button>
        {msg ? <span className="ml-2 text-xs text-ink-muted">{msg}</span> : null}
      </div>
    </details>
  );
}
