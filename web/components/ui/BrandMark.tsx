import { cn } from "@/lib/cn";

/** Marca Matrizar: curva "linha → ponto" + wordmark. Idêntica ao site. */
export function BrandMark({
  className,
  wordmark = true,
}: {
  className?: string;
  wordmark?: boolean;
}) {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <svg
        viewBox="0 0 42 30"
        className="h-[22px] w-auto"
        role="img"
        aria-hidden={wordmark ? true : undefined}
        aria-label={wordmark ? undefined : "Matrizar"}
      >
        <path
          d="M2 20 q7 -3 12 -1 q6 2 10 -5 q2 -4 3 -8"
          fill="none"
          stroke="#CE1A1A"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <circle cx="31" cy="5" r="2.6" fill="#CE1A1A" />
        <circle cx="31" cy="13" r="2.6" fill="#CE1A1A" />
        <circle cx="31" cy="21" r="2.6" fill="#CE1A1A" />
        <circle cx="31" cy="29" r="2.6" fill="#1E1A17" />
      </svg>
      {wordmark ? (
        <span className="font-display text-[1.15rem] font-extrabold tracking-tight text-ink">
          Matrizar
        </span>
      ) : null}
    </span>
  );
}
