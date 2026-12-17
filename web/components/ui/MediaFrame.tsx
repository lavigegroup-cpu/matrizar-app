import { cn } from "@/lib/cn";

/**
 * Moldura para a imagem protagonista (arte / preview da matriz).
 * Fundo sand para respiro, sombra, cantos grandes. Pills flutuantes via `float`.
 */
export function MediaFrame({
  children,
  float,
  className,
  padded = true,
}: {
  children: React.ReactNode;
  float?: React.ReactNode;
  className?: string;
  padded?: boolean;
}) {
  return (
    <div
      className={cn(
        "relative rounded-2xl border border-line bg-sand shadow-feature",
        padded ? "p-3 sm:p-4" : "",
        className,
      )}
    >
      <div className="overflow-hidden rounded-card border border-line bg-card">
        {children}
      </div>
      {float}
    </div>
  );
}

export function FloatPill({
  children,
  pos,
}: {
  children: React.ReactNode;
  pos: "tl" | "tr" | "bl" | "br";
}) {
  const map = {
    tl: "left-1 top-1 sm:left-2 sm:top-2",
    tr: "right-1 top-1 sm:right-2 sm:top-2",
    bl: "bottom-1 left-1 sm:bottom-2 sm:left-2",
    br: "bottom-1 right-1 sm:bottom-2 sm:right-2",
  } as const;
  return (
    <span
      className={cn(
        "absolute inline-flex items-center gap-1 rounded-pill border border-line bg-card/95 px-2.5 py-1 text-xs font-semibold text-body shadow-lift backdrop-blur-sm",
        map[pos],
      )}
    >
      {children}
    </span>
  );
}
