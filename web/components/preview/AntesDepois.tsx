"use client";

import { useState } from "react";
import { cn } from "@/lib/cn";
import { MediaFrame } from "@/components/ui/MediaFrame";

/** Alternador Arte original / Arte preparada. */
export function AntesDepois({
  originalUrl,
  processedUrl,
}: {
  originalUrl: string | null;
  processedUrl: string | null;
}) {
  const [verProcessada, setVerProcessada] = useState(true);
  const src = verProcessada ? processedUrl : originalUrl;

  return (
    <div className="space-y-3">
      <div className="inline-flex rounded-pill border border-line bg-card p-1">
        {[
          { proc: true, label: "Arte preparada", ok: !!processedUrl },
          { proc: false, label: "Arte original", ok: !!originalUrl },
        ].map(({ proc, label, ok }) => (
          <button
            key={label}
            disabled={!ok}
            onClick={() => setVerProcessada(proc)}
            className={cn(
              "rounded-pill px-4 py-2 text-sm font-semibold transition-colors disabled:opacity-40",
              verProcessada === proc ? "bg-red text-white" : "text-ink-muted",
            )}
          >
            {label}
          </button>
        ))}
      </div>
      <MediaFrame padded>
        {src ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={src}
            alt={verProcessada ? "Arte preparada" : "Arte original"}
            className="mx-auto max-h-80 w-auto"
          />
        ) : (
          <div className="flex h-48 items-center justify-center text-ink-muted">
            Sem imagem.
          </div>
        )}
      </MediaFrame>
    </div>
  );
}
