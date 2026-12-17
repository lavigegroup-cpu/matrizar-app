import { cn } from "@/lib/cn";
import {
  IconArt,
  IconFabric,
  IconRuler,
  IconMachine,
  IconStyle,
  IconEye,
  IconCheck,
} from "./Icon";

const STEP_ICONS = [IconArt, IconFabric, IconRuler, IconMachine, IconStyle, IconEye];

/**
 * Indicador de progresso do wizard com ícones (não números).
 * Desktop: trilha completa. Mobile: ícone do passo + "Passo X de N" + barra fina.
 */
export function ProgressBar({
  steps,
  current,
}: {
  steps: string[];
  current: number;
}) {
  const Icon = STEP_ICONS[current] ?? IconArt;
  return (
    <>
      {/* mobile */}
      <div className="sm:hidden">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-red text-white">
            <Icon className="h-4 w-4" />
          </span>
          <div className="min-w-0">
            <p className="font-display text-sm font-bold text-ink">
              {steps[current]}
            </p>
            <p className="text-xs text-ink-muted">
              Passo {current + 1} de {steps.length}
            </p>
          </div>
        </div>
        <div className="mt-2.5 h-1.5 overflow-hidden rounded-pill bg-line">
          <div
            className="h-full rounded-pill bg-red transition-all duration-300"
            style={{ width: `${((current + 1) / steps.length) * 100}%` }}
          />
        </div>
      </div>

      {/* >= sm */}
      <ol className="hidden items-center gap-1.5 sm:flex" aria-label="Progresso">
        {steps.map((label, i) => {
          const done = i < current;
          const active = i === current;
          const Ic = STEP_ICONS[i] ?? IconArt;
          return (
            <li
              key={label}
              className="flex flex-1 flex-col items-center gap-1.5"
            >
              <span
                className={cn(
                  "flex h-9 w-9 items-center justify-center rounded-full",
                  done && "bg-ok text-white",
                  active && "bg-red text-white",
                  !done && !active && "border border-line bg-card text-ink-muted",
                )}
              >
                {done ? (
                  <IconCheck className="h-4 w-4" />
                ) : (
                  <Ic className="h-4 w-4" />
                )}
              </span>
              <span
                className={cn(
                  "text-center text-[11px] leading-tight",
                  active ? "font-semibold text-ink" : "text-ink-muted",
                )}
              >
                {label}
              </span>
            </li>
          );
        })}
      </ol>
    </>
  );
}
