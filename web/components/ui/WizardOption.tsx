"use client";

import { cn } from "@/lib/cn";
import { IconCheck } from "./Icon";

/**
 * Cartão grande selecionável (evolução do RadioCard): mídia opcional + título +
 * descrição. Não depende de hover; área de toque generosa.
 */
export function WizardOption({
  title,
  description,
  media,
  selected,
  onSelect,
  layout = "row",
  className,
}: {
  title: string;
  description?: string;
  media?: React.ReactNode;
  selected: boolean;
  onSelect: () => void;
  layout?: "row" | "stack";
  className?: string;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      onClick={onSelect}
      className={cn(
        "group relative w-full rounded-2xl border-2 bg-card text-left transition-colors",
        selected
          ? "border-red bg-red-tint"
          : "border-line hover:border-step-tecido-solid",
        layout === "row"
          ? "flex items-center gap-2.5 p-3 sm:gap-3 sm:p-3.5"
          : "flex flex-col p-3.5",
        className,
      )}
    >
      {media ? (
        <div
          className={cn(
            "overflow-hidden rounded-field",
            layout === "row"
              ? "h-11 w-11 shrink-0 sm:h-14 sm:w-14"
              : "mb-3 aspect-[16/10] w-full",
          )}
        >
          {media}
        </div>
      ) : null}

      <span className={cn("min-w-0 flex-1", layout === "stack" && "px-0.5")}>
        <span className="block break-words font-display font-bold leading-tight text-ink">
          {title}
        </span>
        {description ? (
          <span className="mt-0.5 block text-sm text-ink-muted">
            {description}
          </span>
        ) : null}
      </span>

      <span
        className={cn(
          "flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2",
          layout === "stack" && "absolute right-3 top-3",
          selected
            ? "border-red bg-red text-white"
            : "border-line bg-card text-transparent",
        )}
        aria-hidden
      >
        <IconCheck className="h-3.5 w-3.5" />
      </span>
    </button>
  );
}
