import { cn } from "@/lib/cn";
import { statusUI, type StatusUI } from "@/lib/design-tokens";
import { IconCheck } from "./Icon";

/** Badge de status com linguagem humana. Nunca expor status interno cru. */
export function StatusBadge({
  status,
  className,
}: {
  status: StatusUI;
  className?: string;
}) {
  const { rotulo, classe } = statusUI[status];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-pill border px-3 py-1 font-display text-xs font-bold",
        classe,
        className,
      )}
    >
      {status === "pronta" ? <IconCheck className="h-3.5 w-3.5" /> : null}
      {rotulo}
    </span>
  );
}

/** Badge neutro genérico. */
export function Badge({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-pill border border-line bg-card px-3 py-1 font-display text-xs font-bold text-ink",
        className,
      )}
    >
      {children}
    </span>
  );
}
