import Link from "next/link";
import { BrandMark } from "./BrandMark";

/** Cabeçalho do app. Marca à esquerda, atalho para a conta à direita. */
export function AppHeader({ nome }: { nome?: string }) {
  const inicial = (nome ?? "").trim().charAt(0).toUpperCase() || "V";
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-bg/90 backdrop-blur supports-[backdrop-filter]:bg-bg/75">
      <div className="container-app flex h-16 items-center justify-between">
        <Link href="/dashboard" aria-label="Início">
          <BrandMark />
        </Link>
        <Link
          href="/conta"
          aria-label="Sua conta"
          className="flex h-9 w-9 items-center justify-center rounded-full bg-red-tint font-display text-sm font-bold text-red"
        >
          {inicial}
        </Link>
      </div>
    </header>
  );
}
