import { redirect } from "next/navigation";
import { CatalogProvider } from "@/components/CatalogProvider";
import { getCatalogo } from "@/lib/catalog";
import { getPerfil } from "@/lib/data";
import { currentUserHasAccess } from "@/lib/commerce/entitlement";

export default async function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const perfil = await getPerfil();
  if (!perfil) redirect("/entrar");
  if (!perfil.onboardingConcluido) redirect("/onboarding");

  // acesso pago = sessão autenticada + entitlement ATIVO (a verdade de acesso).
  // Auth sozinho não basta (spec §15/§30). Helper centralizado, 1x por navegação.
  const acesso = await currentUserHasAccess();
  if (acesso.authenticated && !acesso.hasEntitlement) {
    redirect("/obrigado");
  }

  const catalogo = await getCatalogo();

  return <CatalogProvider value={catalogo}>{children}</CatalogProvider>;
}
