"use client";

import { useState } from "react";
import { cn } from "@/lib/cn";
import { IconCheck, IconWarning } from "./Icon";

type Tone = "ok" | "error";

/**
 * Faixa de estado dispensável. Fase 1: consome `?nova=1` / `?erro=1` já
 * produzidos pelos fluxos. Nunca mostra stack trace, enum ou mensagem do motor.
 */
export function StatusBanner({
  tone,
  title,
  children,
  actions,
  className,
}: {
  tone: Tone;
  title: string;
  children?: React.ReactNode;
  actions?: React.ReactNode;
  className?: string;
}) {
  const [aberto, setAberto] = useState(true);
  if (!aberto) return null;

  const isOk = tone === "ok";
  return (
    <div
      role="status"
      className={cn(
        "flex items-start gap-3 rounded-card border bg-card p-4 shadow-card",
        isOk
          ? "border-ok-border border-l-4 border-l-ok"
          : "border-red/25 border-l-4 border-l-red",
        className,
      )}
    >
      <span
        className={cn(
          "flex h-9 w-9 shrink-0 items-center justify-center rounded-field",
          isOk ? "bg-ok-bg text-ok-text" : "bg-red-tint text-red",
        )}
      >
        {isOk ? <IconCheck className="h-5 w-5" /> : <IconWarning className="h-5 w-5" />}
      </span>

      <div className="min-w-0 flex-1 space-y-2">
        <p className="font-display font-bold leading-snug text-ink">{title}</p>
        {children ? (
          <div className="text-[15px] text-ink-muted">{children}</div>
        ) : null}
        {actions ? <div className="flex flex-wrap gap-2 pt-0.5">{actions}</div> : null}
      </div>

      <button
        type="button"
        onClick={() => setAberto(false)}
        aria-label="Fechar aviso"
        className="-mr-1 -mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-ink-muted hover:bg-sand"
      >
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" aria-hidden>
          <path d="M6 6l12 12M18 6L6 18" />
        </svg>
      </button>
    </div>
  );
}
