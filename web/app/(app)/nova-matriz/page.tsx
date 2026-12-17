import { redirect } from "next/navigation";
import Link from "next/link";
import { WizardShell } from "@/components/wizard/WizardShell";
import { BrandMark } from "@/components/ui/BrandMark";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { getPerfil } from "@/lib/data";

export default async function NovaMatrizPage({
  searchParams,
}: {
  searchParams: { erro?: string };
}) {
  const perfil = await getPerfil();
  if (!perfil) redirect("/entrar");

  return (
    <div className="min-h-dvh">
      <header className="border-b border-line bg-bg/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-3xl items-center px-5">
          <Link href="/dashboard" aria-label="Início">
            <BrandMark />
          </Link>
        </div>
      </header>
      <div className="mx-auto max-w-3xl px-5 py-6">
        {searchParams?.erro === "1" ? (
          <div className="mb-5">
            <StatusBanner tone="error" title="Não conseguimos preparar sua matriz desta vez.">
              Você pode revisar os passos e tentar de novo, ou voltar e trocar a arte.
            </StatusBanner>
          </div>
        ) : null}
        <WizardShell
          formatoPadrao={perfil.maquinaPadrao?.formato ?? perfil.formatoPreferido}
          modeloIdPadrao={perfil.maquinaPadrao?.modeloId ?? null}
        />
      </div>
    </div>
  );
}
