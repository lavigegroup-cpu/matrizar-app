import { redirect } from "next/navigation";
import { getCatalogo } from "@/lib/catalog";
import { getPerfil } from "@/lib/data";
import { OnboardingForm } from "./OnboardingForm";

export default async function OnboardingPage() {
  const perfil = await getPerfil();
  if (!perfil) redirect("/entrar");

  const catalogo = await getCatalogo();
  return <OnboardingForm catalogo={catalogo} nome={perfil.nome} />;
}
