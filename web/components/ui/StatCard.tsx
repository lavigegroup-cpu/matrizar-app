import { cn } from "@/lib/cn";

/** Número grande + rótulo. Grid 2×2 no mobile. */
export function StatCard({
  value,
  label,
  icon,
  className,
}: {
  value: React.ReactNode;
  label: string;
  icon?: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col gap-0.5 rounded-card border border-line bg-card p-4 shadow-card",
        className,
      )}
    >
      {icon ? (
        <span className="mb-1 flex h-8 w-8 items-center justify-center rounded-field bg-sand text-ink-muted">
          {icon}
        </span>
      ) : null}
      <span className="font-display text-2xl font-extrabold leading-none tracking-tight text-ink [font-variant-numeric:tabular-nums]">
        {value}
      </span>
      <span className="text-[13px] text-ink-muted">{label}</span>
    </div>
  );
}

export function StatGrid({ children }: { children: React.ReactNode }) {
  return <div className="grid grid-cols-2 gap-3">{children}</div>;
}
