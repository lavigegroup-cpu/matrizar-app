import { cn } from "@/lib/cn";

/**
 * O motivo da marca "linha → ponto" desenhando-se. Usado em processamento e loaders.
 * Respeita prefers-reduced-motion (globals.css zera a animação).
 */
export function StitchLoader({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 120 60"
      className={cn("h-auto w-40", className)}
      role="img"
      aria-label="Preparando"
    >
      <path
        d="M6 42 q20 -8 34 -4 q16 4 26 -14 q5 -10 8 -18"
        fill="none"
        stroke="#CE1A1A"
        strokeWidth="4"
        strokeLinecap="round"
        strokeDasharray="120"
        style={{
          animation: "stitch-draw 1.6s ease-in-out infinite alternate",
        }}
      />
      {[
        { cx: 40, cy: 38, delay: "0s", fill: "#CE1A1A" },
        { cx: 66, cy: 24, delay: ".15s", fill: "#CE1A1A" },
        { cx: 82, cy: 14, delay: ".3s", fill: "#CE1A1A" },
        { cx: 74, cy: 6, delay: ".45s", fill: "#1E1A17" },
      ].map((d, i) => (
        <circle
          key={i}
          cx={d.cx}
          cy={d.cy}
          r="4.4"
          fill={d.fill}
          style={{
            transformOrigin: `${d.cx}px ${d.cy}px`,
            animation: `stitch-dot 1.6s ease-in-out ${d.delay} infinite alternate`,
          }}
        />
      ))}
    </svg>
  );
}

/** Checklist de passos de um processamento. */
export function StepChecklist({
  steps,
  current,
}: {
  steps: string[];
  current: number;
}) {
  return (
    <ul className="space-y-2.5">
      {steps.map((t, i) => {
        const done = i < current;
        const active = i === current;
        return (
          <li
            key={t}
            className={cn(
              "flex items-center gap-3 rounded-card border border-line bg-card p-3.5",
              !done && !active && "opacity-60",
            )}
          >
            <span
              className={cn(
                "flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-white",
                done ? "bg-ok" : active ? "bg-red" : "bg-line",
              )}
            >
              {done ? (
                <svg
                  viewBox="0 0 24 24"
                  className="h-3.5 w-3.5"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden
                >
                  <path d="M20 6L9 17l-5-5" />
                </svg>
              ) : null}
            </span>
            <span
              className={cn(
                "text-[15px]",
                active ? "font-semibold text-ink" : "text-body",
              )}
            >
              {t}
              {active ? "…" : ""}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
