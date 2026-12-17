"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { createClient } from "@/lib/supabase/server";
import { getCatalogo } from "@/lib/catalog";
import type { Json } from "@/lib/database.types";
import type { Formato } from "@/lib/types";

export async function salvarMaquina(formData: FormData) {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/entrar");

  const marcaId = String(formData.get("marcaId") ?? "");
  const modeloId = String(formData.get("modeloId") ?? "");
  const formatoManual = String(formData.get("formato") ?? "") as Formato | "";

  const catalogo = await getCatalogo();
  const marca = catalogo.marcas.find((m) => m.id === marcaId);
  const modelo = catalogo.modelos.find((m) => m.id === modeloId);

  const formato: Formato =
    (modelo?.formatos[0] as Formato | undefined) ||
    (formatoManual || "PES");

  const { data: maquina, error } = await supabase
    .from("user_machines")
    .insert({
      user_id: user.id,
      brand_text: marca?.nome ?? null,
      model_id: modelo?.id ?? null,
      model_text: modelo?.nome ?? null,
      format: formato,
      hoops: (modelo?.bastidores ?? []) as unknown as Json,
      is_default: true,
    })
    .select("id")
    .single();

  if (error || !maquina) {
    redirect("/onboarding?erro=1");
  }

  await supabase
    .from("profiles")
    .update({
      default_machine_id: maquina.id,
      preferred_format: formato,
      onboarding_done: true,
    })
    .eq("id", user.id);

  revalidatePath("/", "layout");
  redirect("/nova-matriz");
}
