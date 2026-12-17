import Link from "next/link";
import { cn } from "@/lib/cn";
import { dimensoes, dataRelativa } from "@/lib/format";
import { statusMatrizToUI } from "@/lib/design-tokens";
import { StatusBadge } from "@/components/ui/Badge";
import { Pill } from "@/components/ui/Pill";
import type { Matriz } from "@/lib/types";

/** Card visual de projeto/matriz. Substitui a linha de tabela. */
export function ProjectCard({
  m,
  thumbUrl,
  tecidoNome,
  className,
}: {
  m: Matriz;
  thumbUrl?: string | null;
  tecidoNome?: string | null;
  className?: string;
}) {
  return (
    <Link
      href={`/matriz/${m.id}`}
      className={cn(
        "group block overflow-hidden rounded-card border border-line bg-card shadow-card transition-shadow hover:shadow-feature",
        className,
      )}
    >
      <div className="relative aspect-[4/3] overflow-hidden border-b border-line bg-sand">
        {thumbUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={thumbUrl}
            alt=""
            width={480}
            height={360}
            className="h-full w-full object-contain p-3"
            loading="lazy"
            decoding="async"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-4xl opacity-80">
            {m.emojiCapa || "🧵"}
          </div>
        )}
        {m.favorita ? (
          <span
            className="absolute right-2 top-2 text-red drop-shadow"
            aria-label="Favorita"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden>
              <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1L12 21l7.7-7.6 1.1-1a5.5 5.5 0 0 0 0-7.8z" />
            </svg>
          </span>
        ) : null}
      </div>
      <div className="flex flex-col gap-2 p-4">
        <p className="truncate font-display font-bold text-ink">{m.nome}</p>
        <div className="flex flex-wrap gap-1.5">
          {tecidoNome ? (
            <Pill className="px-2.5 py-1 text-xs">{tecidoNome}</Pill>
          ) : null}
          <Pill className="px-2.5 py-1 text-xs">
            {dimensoes(m.largura, m.altura)}
          </Pill>
          <Pill className="px-2.5 py-1 text-xs">{m.formato}</Pill>
        </div>
        <div className="flex items-center justify-between gap-2">
          <StatusBadge status={statusMatrizToUI(m.status)} />
          <span className="shrink-0 text-xs text-ink-muted">
            {dataRelativa(m.criadaEm)}
          </span>
        </div>
      </div>
    </Link>
  );
}
