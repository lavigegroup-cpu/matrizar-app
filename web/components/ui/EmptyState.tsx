import { cn } from "@/lib/cn";
import { AssetPlaceholder } from "./AssetPlaceholder";

/** Estado vazio: ilustração + título humano + 1 ação. */
export function EmptyState({
  title,
  description,
  action,
  illustration,
  className,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
  illustration?: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center gap-4 rounded-card border border-line bg-card px-6 py-10 text-center shadow-card",
        className,
      )}
    >
      <div className="w-full max-w-[15rem]">
        {illustration ?? (
          <AssetPlaceholder label="Ilustração" step="previa" ratio="4/3" />
        )}
      </div>
      <div className="space-y-1">
        <h3 className="text-lg font-bold">{title}</h3>
        {description ? (
          <p className="mx-auto max-w-[24rem] text-sm text-ink-muted">
            {description}
          </p>
        ) : null}
      </div>
      {action}
    </div>
  );
}
