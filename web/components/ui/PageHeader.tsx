import { cn } from "@/lib/cn";

/** Cabeçalho de página: eyebrow opcional + título + subtítulo. */
export function PageHeader({
  eyebrow,
  title,
  subtitle,
  className,
  action,
}: {
  eyebrow?: string;
  title: string;
  subtitle?: string;
  className?: string;
  action?: React.ReactNode;
}) {
  return (
    <header className={cn("space-y-1.5", className)}>
      {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
      <div className="flex items-start justify-between gap-3">
        <h1 className="text-[clamp(1.55rem,6vw,2rem)] font-extrabold">{title}</h1>
        {action}
      </div>
      {subtitle ? (
        <p className="max-w-reading text-ink-muted">{subtitle}</p>
      ) : null}
    </header>
  );
}

/** Cabeçalho de seção dentro de uma página: título + link opcional. */
export function SectionHeader({
  title,
  href,
  linkLabel = "Ver todos",
  className,
}: {
  title: string;
  href?: string;
  linkLabel?: string;
  className?: string;
}) {
  return (
    <div className={cn("flex items-baseline justify-between gap-3", className)}>
      <h2 className="text-lg font-bold">{title}</h2>
      {href ? (
        <a
          href={href}
          className="shrink-0 font-display text-sm font-bold text-red"
        >
          {linkLabel} →
        </a>
      ) : null}
    </div>
  );
}
