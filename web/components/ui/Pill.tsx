import { cn } from "@/lib/cn";

/** Chip de metadado (tecido, dimensão, formato, nº de cores). */
export function Pill({
  children,
  icon,
  className,
  floating,
}: {
  children: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
  floating?: boolean;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-pill border border-line px-3.5 py-2 text-sm font-medium text-body",
        floating ? "bg-card/95 shadow-lift backdrop-blur-sm" : "bg-card",
        className,
      )}
    >
      {icon}
      {children}
    </span>
  );
}

export function PillRow({
  items,
  className,
}: {
  items: React.ReactNode[];
  className?: string;
}) {
  return (
    <div className={cn("flex flex-wrap gap-2", className)}>
      {items.filter(Boolean).map((it, i) => (
        <Pill key={i}>{it}</Pill>
      ))}
    </div>
  );
}
