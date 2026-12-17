import { cn } from "@/lib/cn";

type Step = "arte" | "tecido" | "tamanho" | "maquina" | "estilo" | "previa";

const tintBg: Record<Step, string> = {
  arte: "bg-step-arte-tint",
  tecido: "bg-step-tecido-tint",
  tamanho: "bg-step-tamanho-tint",
  maquina: "bg-step-maquina-tint",
  estilo: "bg-step-estilo-tint",
  previa: "bg-step-previa-tint",
};

export function Card({
  className,
  children,
  as: As = "div",
  tint,
  ...rest
}: {
  className?: string;
  children: React.ReactNode;
  as?: "div" | "section" | "article" | "li";
  tint?: Step;
} & React.HTMLAttributes<HTMLElement>) {
  return (
    <As
      className={cn(
        "rounded-card border shadow-card",
        tint ? cn(tintBg[tint], "border-black/[0.06]") : "border-line bg-card",
        className,
      )}
      {...rest}
    >
      {children}
    </As>
  );
}

export function CardBody({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return <div className={cn("p-5", className)}>{children}</div>;
}
