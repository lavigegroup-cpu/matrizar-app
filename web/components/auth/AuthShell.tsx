import { BrandMark } from "@/components/ui/BrandMark";
import { StitchArt } from "@/components/ui/StitchArt";

const PROVAS = [
  "Formatos PES, DST e JEF do mesmo projeto",
  "Matriz preparada para o seu tecido e tamanho",
  "Prévia dos pontos antes de baixar",
];

/**
 * Moldura das telas de entrar / cadastrar / criar-senha.
 *
 * - MOBILE (< lg): coluna única centralizada — mesmo layout aprovado.
 * - DESKTOP (>= lg): composição centrada (max-w ~1120px), grid ~0.9fr / 1.1fr,
 *   painel de apoio à esquerda (marca + ilustração + headline + 3 provas
 *   funcionais, sem preço/upsell) e formulário à direita com presença.
 */
export function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
  footer: React.ReactNode;
}) {
  return (
    <div className="flex min-h-dvh flex-col justify-center">
      <div className="mx-auto w-full max-w-[1120px] px-5 py-12 sm:px-10 lg:grid lg:grid-cols-[0.9fr_1.1fr] lg:items-center lg:gap-20 lg:px-14 lg:py-16">
        {/* painel de apoio — só desktop */}
        <aside className="hidden lg:flex lg:flex-col lg:gap-8 lg:self-stretch lg:justify-center lg:rounded-[24px] lg:bg-sand lg:p-12">
          <BrandMark />
          <StitchArt className="h-auto w-full max-w-[320px]" />
          <div className="space-y-2.5">
            <p className="font-display text-[1.6rem] font-extrabold leading-tight text-ink">
              Prepare as suas matrizes sem depender de ninguém.
            </p>
            <p className="text-[15px] text-ink-muted">
              Da arte da cliente ao arquivo pronto para a sua máquina.
            </p>
          </div>
          <ul className="space-y-2.5">
            {PROVAS.map((p) => (
              <li key={p} className="flex items-start gap-2.5 text-[14px] text-body">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-ok-bg text-ok-text">
                  <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
                    <path d="M20 6L9 17l-5-5" />
                  </svg>
                </span>
                {p}
              </li>
            ))}
          </ul>
        </aside>

        {/* formulário */}
        <main className="mx-auto w-full max-w-sm lg:mx-0 lg:max-w-[440px]">
          <div className="mb-7 lg:hidden">
            <BrandMark />
          </div>
          <h1 className="text-[clamp(1.6rem,6vw,2rem)] font-extrabold lg:text-[2.1rem]">
            {title}
          </h1>
          <p className="mt-1.5 text-ink-muted lg:text-[17px]">{subtitle}</p>
          <div className="mt-6">{children}</div>
          <div className="mt-5 text-center text-sm text-ink-muted lg:text-left">
            {footer}
          </div>
        </main>
      </div>
    </div>
  );
}
