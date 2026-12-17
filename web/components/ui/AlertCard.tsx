import { cn } from "@/lib/cn";
import { IconWarning } from "./Icon";

type Tone = "attention" | "info" | "ok";

const tones: Record<Tone, { wrap: string; ic: string }> = {
  attention: {
    wrap: "border-red/25 border-l-4 border-l-red",
    ic: "bg-red-tint text-red",
  },
  info: {
    wrap: "border-line border-l-4 border-l-step-tamanho-solid",
    ic: "bg-step-tamanho-tint text-step-tamanho-text",
  },
  ok: {
    wrap: "border-ok-border border-l-4 border-l-ok",
    ic: "bg-ok-bg text-ok-text",
  },
};

/** Card de atenção elegante. Linguagem humana — nunca códigos técnicos na UI normal. */
export function AlertCard({
  title,
  children,
  tone = "attention",
  icon,
  actions,
  className,
}: {
  title: string;
  children?: React.ReactNode;
  tone?: Tone;
  icon?: React.ReactNode;
  actions?: React.ReactNode;
  className?: string;
}) {
  const t = tones[tone];
  return (
    <div
      className={cn(
        "flex flex-col gap-3 rounded-card border bg-card p-4 shadow-card",
        t.wrap,
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <span
          className={cn(
            "flex h-9 w-9 shrink-0 items-center justify-center rounded-field",
            t.ic,
          )}
        >
          {icon ?? <IconWarning className="h-5 w-5" />}
        </span>
        <h3 className="pt-1 text-base font-bold leading-snug">{title}</h3>
      </div>
      {children ? (
        <div className="text-sm text-ink-muted [&_a]:font-semibold [&_a]:text-red">
          {children}
        </div>
      ) : null}
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  );
}
