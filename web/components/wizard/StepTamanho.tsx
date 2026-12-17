"use client";

import { cn } from "@/lib/cn";
import { dimensoes } from "@/lib/format";
import { tamanhosRapidos } from "@/lib/ui-constants";
import { useWizard } from "@/store/wizard";

function Stepper({
  label,
  value,
  onChange,
  disabled,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  disabled?: boolean;
}) {
  return (
    <div className="space-y-1.5">
      <span className="block text-sm font-semibold text-ink">{label}</span>
      <div
        className={cn(
          "flex items-stretch overflow-hidden rounded-field border border-line bg-card",
          disabled && "opacity-60",
        )}
      >
        <button
          type="button"
          aria-label={`Diminuir ${label}`}
          disabled={disabled}
          onClick={() => onChange(Math.max(1, Math.round((value - 0.5) * 10) / 10))}
          className="w-11 shrink-0 text-xl font-bold text-ink-muted hover:bg-sand disabled:pointer-events-none"
        >
          −
        </button>
        <input
          type="number"
          inputMode="decimal"
          min={1}
          step={0.5}
          value={value}
          disabled={disabled}
          onChange={(e) => onChange(Number(e.target.value) || 0)}
          className="w-full border-x border-line bg-transparent px-2 py-3 text-center text-base font-semibold focus:outline-none disabled:text-ink-muted [appearance:textfield] [&::-webkit-inner-spin-button]:appearance-none"
        />
        <button
          type="button"
          aria-label={`Aumentar ${label}`}
          disabled={disabled}
          onClick={() => onChange(Math.round((value + 0.5) * 10) / 10)}
          className="w-11 shrink-0 text-xl font-bold text-ink-muted hover:bg-sand disabled:pointer-events-none"
        >
          +
        </button>
      </div>
    </div>
  );
}

export function StepTamanho() {
  const s = useWizard();
  const ratio = s.alturaCm > 0 ? s.larguraCm / s.alturaCm : 1;

  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Tamanho</p>
        <h1 className="text-2xl">Que tamanho vai ter?</h1>
        <p className="mt-1 text-ink-muted">
          Informe a largura. A altura acompanha a proporção da arte.
        </p>
      </div>

      {/* size preview */}
      <div className="flex items-center justify-center rounded-card border border-step-tamanho-solid/25 bg-step-tamanho-tint/50 p-6">
        <div
          className="flex items-center justify-center rounded-md border-2 border-dashed border-step-tamanho-solid/50 bg-card/70"
          style={{
            width: `${Math.min(72, Math.max(24, ratio * 44))}%`,
            aspectRatio: `${Math.max(0.2, ratio)}`,
            maxHeight: 160,
            minHeight: 56,
          }}
        >
          <span className="px-2 text-center text-xs font-semibold text-step-tamanho-text">
            {dimensoes(s.larguraCm, s.alturaCm)}
          </span>
        </div>
      </div>
      <p className="text-center text-xs text-ink-muted">
        Referência aproximada de proporção.
      </p>

      <div className="flex flex-wrap gap-2">
        {tamanhosRapidos.map((t) => (
          <button
            key={t}
            onClick={() => s.definirLargura(t)}
            className={cn(
              "rounded-pill border px-4 py-2 text-sm font-semibold",
              s.larguraCm === t
                ? "border-red bg-red text-white"
                : "border-line bg-card",
            )}
          >
            {t} cm
          </button>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-4">
        <Stepper
          label="Largura (cm)"
          value={s.larguraCm}
          onChange={(v) => s.definirLargura(v)}
        />
        <Stepper
          label="Altura (cm)"
          value={s.alturaCm}
          disabled={s.manterProporcao}
          onChange={(v) => s.definirAltura(v)}
        />
      </div>

      <label className="flex items-center gap-3">
        <input
          type="checkbox"
          className="h-5 w-5 accent-red"
          checked={s.manterProporcao}
          onChange={(e) => s.set({ manterProporcao: e.target.checked })}
        />
        <span className="text-sm">Manter proporção da arte</span>
      </label>
    </div>
  );
}
