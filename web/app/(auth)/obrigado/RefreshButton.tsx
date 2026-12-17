"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";

/**
 * "Atualizar" da página /obrigado.
 *
 * PROBLEMA que resolve: o botão era `<Link href="/obrigado">`, ou seja, um link
 * do next/link apontando para a MESMA rota em que o usuário já está. O App Router
 * trata clique em `<Link>` para a URL atual como no-op — sem navegação, sem
 * re-render do server component, sem refresh. `dynamic = "force-dynamic"` não
 * ajuda (é sobre cache de resposta, não sobre re-render). Resultado: clicar não
 * fazia absolutamente nada e o estado real da compra nunca era reconsultado.
 *
 * `router.refresh()` re-executa o server component desta rota (re-lê o cookie
 * mtz_thx e re-chama resolveAccessSession) sem full reload. NÃO cria entitlement,
 * não toca em query params, não altera dados de compra — apenas reconsulta o
 * estado persistido.
 */
export function RefreshButton({ label = "Atualizar" }: { label?: string }) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();

  return (
    <button
      type="button"
      onClick={() => startTransition(() => router.refresh())}
      disabled={pending}
      aria-busy={pending}
      className="inline-flex min-h-[3.375rem] w-full items-center justify-center gap-2 rounded-btn border border-line bg-card px-6 font-display text-[1.0625rem] font-bold text-ink transition-colors duration-150 hover:bg-sand active:bg-sand disabled:pointer-events-none disabled:opacity-60"
    >
      {pending ? "Atualizando…" : label}
    </button>
  );
}
