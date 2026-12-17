"use client";

import { WizardOption } from "./WizardOption";

/** Compat: encaminha para o novo WizardOption. */
export function RadioCard({
  title,
  description,
  emoji,
  selected,
  onSelect,
  className,
}: {
  title: string;
  description?: string;
  emoji?: string;
  selected: boolean;
  onSelect: () => void;
  className?: string;
}) {
  return (
    <WizardOption
      title={title}
      description={description}
      selected={selected}
      onSelect={onSelect}
      className={className}
      media={
        emoji ? (
          <div className="flex h-full w-full items-center justify-center bg-sand text-2xl">
            {emoji}
          </div>
        ) : undefined
      }
    />
  );
}
