import { cn } from "@/lib/cn";
import { IconThread } from "./Icon";

type Step = "arte" | "tecido" | "tamanho" | "maquina" | "estilo" | "previa";

const tint: Record<Step, string> = {
  arte: "bg-step-arte-tint text-step-arte-text",
  tecido: "bg-step-tecido-tint text-step-tecido-text",
  tamanho: "bg-step-tamanho-tint text-step-tamanho-text",
  maquina: "bg-step-maquina-tint text-step-maquina-text",
  estilo: "bg-step-estilo-tint text-step-estilo-text",
  previa: "bg-step-previa-tint text-step-previa-text",
};

/**
 * Placeholder elegante para assets ainda não gerados (ver docs/ux-redesign-plan.md §6-7).
 * Nunca stock genérico. Some assim que a imagem real entra em /public.
 */
export function AssetPlaceholder({
  label,
  step = "previa",
  ratio = "4/3",
  icon,
  className,
}: {
  label: string;
  step?: Step;
  ratio?: string;
  icon?: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-2 rounded-card border border-black/[0.06] p-6 text-center",
        tint[step],
        className,
      )}
      style={{ aspectRatio: ratio }}
    >
      <span className="opacity-70">{icon ?? <IconThread className="h-7 w-7" />}</span>
      <span className="max-w-[16rem] text-[13px] font-medium leading-snug opacity-80">
        {label}
      </span>
    </div>
  );
}
