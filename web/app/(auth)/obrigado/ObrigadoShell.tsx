import type { ReactNode } from "react";
import { BrandMark } from "@/components/ui/BrandMark";

/**
 * Moldura da página /obrigado.
 *
 * - MOBILE (< lg): idêntico ao layout aprovado — coluna única centralizada,
 *   max-w-sm, BrandMark no topo, h1 + subtítulo + conteúdo do estado.
 * - DESKTOP (>= lg): composição centralizada (max-w 1200px), grid 0.9fr / 1.1fr
 *   com o conteúdo numa faixa central da tela (não nas duas extremidades).
 *   Painel esquerdo = apoio (logo, visual de bordado, headline, 3 passos), sem
 *   CTA comercial. Bloco direito = confirmação com presença visual maior.
 *
 * Não reutiliza `AuthShell` de propósito, para não afetar /entrar e /cadastrar.
 */

const STEPS = [
  { n: "1", label: "Envie sua arte" },
  { n: "2", label: "A Matrizar prepara" },
  { n: "3", label: "Baixe para sua máquina" },
];

/** Motivo "linha vira ponto" — mesma linguagem da marca, em tamanho maior. */
function StitchArt() {
  return (
    <svg
      viewBox="0 0 340 190"
      className="h-auto w-full max-w-[340px]"
      role="img"
      aria-label="Da linha ao ponto"
    >
      <path
        d="M14 150 q70 -46 140 -22 q78 26 108 -70 q12 -38 18 -46"
        fill="none"
        stroke="#CE1A1A"
        strokeWidth="4"
        strokeLinecap="round"
        strokeDasharray="0.5 15"
      />
      <circle cx="300" cy="16" r="6" fill="#CE1A1A" />
      <circle cx="300" cy="46" r="6" fill="#CE1A1A" />
      <circle cx="300" cy="76" r="6" fill="#CE1A1A" />
      <circle cx="300" cy="106" r="6" fill="#1E1A17" />
    </svg>
  );
}

export function ObrigadoShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <div className="flex min-h-dvh flex-col justify-center">
      <div className="mx-auto w-full max-w-[1200px] px-5 py-12 sm:px-10 lg:grid lg:grid-cols-[0.9fr_1.1fr] lg:items-center lg:gap-20 lg:px-16 lg:py-16 xl:gap-24">
        {/* ---- painel de apoio — só desktop ---- */}
        <aside className="hidden lg:flex lg:flex-col lg:gap-8 lg:self-stretch lg:justify-center lg:rounded-[24px] lg:bg-sand lg:p-12">
          <BrandMark />
          <StitchArt />
          <div className="space-y-2.5">
            <p className="font-display text-[1.6rem] font-extrabold leading-tight text-ink">
              Da arte da cliente à matriz na sua máquina.
            </p>
            <p className="text-[15px] text-ink-muted">
              Sem programa complicado, sem esperar ninguém.
            </p>
          </div>
          <ol className="space-y-3">
            {STEPS.map((s) => (
              <li key={s.n} className="flex items-center gap-3 text-[14px] text-body">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-card font-display text-[13px] font-bold text-red">
                  {s.n}
                </span>
                {s.label}
              </li>
            ))}
          </ol>
        </aside>

        {/* ---- bloco de confirmação ---- */}
        <main className="mx-auto w-full max-w-sm lg:mx-0 lg:max-w-[520px]">
          <div className="mb-7 lg:hidden">
            <BrandMark />
          </div>
          <span className="mb-3 hidden items-center gap-2 rounded-full border border-ok-border bg-ok-bg px-3 py-1 text-[12px] font-semibold uppercase tracking-wide text-ok-text lg:inline-flex">
            <span className="h-2 w-2 rounded-full bg-ok" />
            Pagamento confirmado
          </span>
          <h1 className="text-[clamp(1.6rem,6vw,2rem)] font-extrabold lg:text-[2.15rem]">
            {title}
          </h1>
          <p className="mt-1.5 text-ink-muted lg:text-[17px]">{subtitle}</p>
          <div className="mt-6">{children}</div>
          <p className="mt-5 text-center text-sm text-ink-muted lg:text-left lg:text-xs">
            © 2026 Matrizar
          </p>
        </main>
      </div>
    </div>
  );
}
