import type { PatternResumo } from "@/lib/data";

/** Visão técnica — só com ?debug=1. Herda fontes/cores/tokens, mas mantém densidade. */
export function MatrizDebug({ pattern }: { pattern: PatternResumo }) {
  const linhas: [string, string][] = [
    ["engine", pattern.engineVersion ?? "—"],
    ["objetos", String(pattern.objectCount)],
    [
      "classes",
      `line ${pattern.lineCandidates} · narrow ${pattern.narrowRegions} · fill ${pattern.filledRegions} · small ${pattern.tooSmall}`,
    ],
    [
      "tecido · preset",
      `${pattern.fabricType ?? "—"} v${pattern.fabricPresetVersion ?? "—"} (${pattern.fabricPresetPhysicalStatus ?? "UNVERIFIED"})`,
    ],
    [
      "running",
      `${pattern.runningObjectCount} obj · ${pattern.runningStitchCount} pts · ${pattern.runningPathLengthMm.toFixed(1)} mm · médio ${pattern.avgStitchLengthMm.toFixed(2)} mm`,
    ],
    [
      "fill",
      `${pattern.fillObjectCount} obj · ${pattern.fillStitchCount} pts · rows ${pattern.fillRowCount} · jumps ${pattern.fillJumpCount} · ${pattern.fillAreaMm2.toFixed(0)} mm² · travel ${pattern.internalTravelMm.toFixed(1)} mm · âng ${pattern.fillAnglesUsed.join("/") || "—"}`,
    ],
    [
      "satin",
      `${pattern.satinObjectCount} obj · ${pattern.satinStitchCount} pts · pares ${pattern.satinPairCount} · splits ${pattern.satinSplitCount} · larg ${pattern.avgSatinWidthMm.toFixed(1)}/${pattern.maxSatinWidthMm.toFixed(1)} mm`,
    ],
    [
      "underlay",
      `${pattern.underlayStitchCount} pts · ${pattern.underlayPathLengthMm.toFixed(1)} mm · compensados ${pattern.compensatedObjectCount}`,
    ],
    ["top / total", `${pattern.topStitchCount} / ${pattern.totalStitchCount}`],
    ["cantos agudos / adaptativos", `${pattern.sharpCornerCount} / +${pattern.adaptivePointsAdded}`],
    ["caminhos fechados", String(pattern.closedPathCount)],
    ["pendentes", String(pattern.pendingObjectCount)],
    ["validação", pattern.validationOk ? "OK" : "com erros"],
    ["ready_for_export", String(pattern.readyForExport)],
    ["ready_for_machine_export", String(pattern.readyForMachineExport)],
    ["sequência", pattern.objectOrder.join(" → ") || "—"],
    [
      "seq jumps/trims/cores",
      `${pattern.sequenceJumpCount} / ${pattern.sequenceTrimCount} / ${pattern.sequenceColorChangeCount} · travel ${pattern.sequenceTravelDistanceMm.toFixed(1)} mm`,
    ],
    [
      "seq custo",
      `${pattern.sequenceNaiveCost.toFixed(0)} → ${pattern.sequenceOptimizedCost.toFixed(0)} (ganho ${pattern.sequenceOptimizationGainPct.toFixed(1)}%)`,
    ],
    ["seq ok", String(pattern.sequenceOk)],
    [
      "simulação",
      `${pattern.simulationStitchCount} pts · jumps ${pattern.simulationJumpCount} · trims ${pattern.simulationTrimCount} · ${pattern.simulationTotalSeconds.toFixed(0)}s (UNVERIFIED_DEFAULT)`,
    ],
    [
      "densidade",
      `hotspots ${pattern.simulationDensityHotspots} · max pen/célula ${pattern.simulationMaxPenetrations}`,
    ],
    [
      "micro/long/jump",
      `${pattern.simulationMicrostitchTop} / ${pattern.simulationLongStitchTop} / ${pattern.simulationLongestJumpMm.toFixed(1)} mm`,
    ],
    ["avisos simulação", pattern.simulationWarnings.join(", ") || "—"],
    ["simulation ok", String(pattern.simulationOk)],
  ];

  return (
    <details className="rounded-card border border-line bg-card p-4 open:shadow-card">
      <summary className="cursor-pointer font-display text-sm font-bold text-ink">
        Dados técnicos ({pattern.engineVersion})
      </summary>

      <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-[11px]">
        {linhas.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-ink-muted">{k}</dt>
            <dd className="text-right font-mono [font-variant-numeric:tabular-nums]">
              {v}
            </dd>
          </div>
        ))}
      </dl>

      <div className="mt-4 space-y-3">
        {[
          [pattern.techPreviewUrl, "Preview técnico"],
          [pattern.finalPreviewDebugUrl, "Prévia final com underlay"],
          [pattern.techPreviewGlobalUrl, "Sequência global"],
        ].map(([u, alt]) =>
          u ? (
            <div
              key={alt as string}
              className="overflow-hidden rounded-field border border-line bg-card"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={u as string} alt={alt as string} className="mx-auto w-full" />
            </div>
          ) : null,
        )}
      </div>

      {pattern.objetos.length > 0 ? (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-[11px] [font-variant-numeric:tabular-nums]">
            <thead className="text-ink-muted">
              <tr>
                {["#", "seq", "dir", "classe", "estratégia", "status", "área", "âng", "rows", "jmp", "pares", "split", "larg", "pts", "min/med/máx", "avisos"].map(
                  (h) => (
                    <th key={h} className="whitespace-nowrap pr-2 font-medium">
                      {h}
                    </th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {pattern.objetos.map((o) => (
                <tr key={o.id} className="border-t border-line align-top">
                  <td className="pr-2">{o.id}</td>
                  <td className="pr-2">{o.sequence_index ?? "—"}</td>
                  <td className="pr-2">{o.sequence_direction ?? "—"}</td>
                  <td className="pr-2 whitespace-nowrap">{o.classification ?? "—"}</td>
                  <td className="pr-2 whitespace-nowrap">{o.strategy ?? "—"}</td>
                  <td className="pr-2">{o.status}</td>
                  <td className="pr-2">{o.area_mm2?.toFixed(1) ?? "—"}</td>
                  <td className="pr-2">{o.angle_deg?.toFixed(0) ?? "—"}</td>
                  <td className="pr-2">{o.row_count ?? "—"}</td>
                  <td className="pr-2">{o.jump_count ?? "—"}</td>
                  <td className="pr-2">{o.pair_count ?? "—"}</td>
                  <td className="pr-2">{o.split_count ?? "—"}</td>
                  <td className="pr-2">
                    {o.width_avg_mm != null ? o.width_avg_mm.toFixed(1) : "—"}
                  </td>
                  <td className="pr-2">{o.stitch_count}</td>
                  <td className="pr-2 whitespace-nowrap">
                    {o.min_mm?.toFixed(2) ?? "—"}/{o.avg_mm?.toFixed(2) ?? "—"}/
                    {o.max_mm?.toFixed(2) ?? "—"}
                  </td>
                  <td className="max-w-[10rem]">{o.warnings.join(", ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </details>
  );
}
