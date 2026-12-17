"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { createClient } from "@/lib/supabase/server";
import { getCatalogo } from "@/lib/catalog";
import { gerarPattern } from "@/app/(app)/nova-matriz/arte-actions";
import type { Estilo, Formato, TipoArte } from "@/lib/types";

async function exigirUsuario() {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/entrar");
  return { supabase, user };
}

export async function gerarMatriz(formData: FormData) {
  const { supabase, user } = await exigirUsuario();

  const projectId = String(formData.get("projectId") ?? "") || null;
  const nome = String(formData.get("nome") ?? "").trim() || "Minha matriz";
  const larguraMm = Math.round(Number(formData.get("larguraCm") ?? 10) * 10);
  const alturaMm = Math.round(Number(formData.get("alturaCm") ?? 10) * 10);
  const formato = (String(formData.get("formato") ?? "PES") || "PES") as Formato;
  const estilo = (String(formData.get("estilo") ?? "automatico") || "automatico") as Estilo;
  const tecidoId = String(formData.get("tecidoId") ?? "") || null;
  const tipoArte = (String(formData.get("tipoArte") ?? "") || null) as TipoArte | null;
  const bastidor = String(formData.get("bastidorRotulo") ?? "") || null;
  const modeloId = String(formData.get("modeloId") ?? "") || null;
  const escolherPeloFormato = String(formData.get("escolherPeloFormato") ?? "") === "1";

  const catalogo = await getCatalogo();
  const modelo = catalogo.modelos.find((m) => m.id === modeloId);
  const machineSnapshot = escolherPeloFormato
    ? { formato }
    : modelo
      ? {
          marcaId: modelo.marcaId,
          modeloId: modelo.id,
          modelo: modelo.nome,
          formato,
        }
      : { formato };

  const campos = {
    name: nome,
    format: formato,
    width_mm: larguraMm,
    height_mm: alturaMm,
    style: estilo,
    fabric_id: tecidoId,
    art_type: tipoArte,
    hoop_label: bastidor,
    machine: machineSnapshot,
    // status interno: a arte foi preparada. NAO significa "matriz pronta para bordar".
    status: "pronta" as const,
  };

  let id = projectId;
  if (projectId) {
    // atualiza o rascunho ja criado no passo "Arte" (mantem a imagem processada)
    const { error } = await supabase
      .from("projects")
      .update(campos)
      .eq("id", projectId)
      .eq("user_id", user.id);
    if (error) redirect("/nova-matriz?erro=1");
  } else {
    const { data, error } = await supabase
      .from("projects")
      .insert({ user_id: user.id, ...campos })
      .select("id")
      .single();
    if (error || !data) redirect("/nova-matriz?erro=1");
    id = data.id;
  }

  // Fase 4: constroi a representacao interna de bordado (sem pontos reais/export).
  // Se so mudou tecido/tamanho, reusa a arte processada (nao reprocessa imagem).
  if (id) {
    try {
      await gerarPattern(id);
    } catch {
      /* pattern falhou — o projeto ainda existe; a tela mostra o estado */
    }
  }

  await supabase.from("usage_events").insert({
    user_id: user.id,
    project_id: id,
    operation: "gerar_matriz",
  });

  revalidatePath("/dashboard");
  redirect(`/matriz/${id}?nova=1`);
}

export async function alternarFavorita(projectId: string, valor: boolean) {
  const { supabase } = await exigirUsuario();
  await supabase.from("projects").update({ is_favorite: valor }).eq("id", projectId);
  revalidatePath(`/matriz/${projectId}`);
  revalidatePath("/dashboard");
}

export async function enviarFeedback(
  projectId: string,
  rating: "otimo" | "bom" | "ajustei",
  reason?: string,
) {
  const { supabase, user } = await exigirUsuario();
  await supabase.from("feedback").insert({
    user_id: user.id,
    project_id: projectId,
    rating,
    reason: reason ?? null,
  });
  revalidatePath(`/matriz/${projectId}`);
}

export async function duplicarMatriz(projectId: string) {
  const { supabase, user } = await exigirUsuario();

  const { data: orig } = await supabase
    .from("projects")
    .select("*")
    .eq("id", projectId)
    .maybeSingle();
  if (!orig) redirect("/dashboard");

  const { data: nova, error } = await supabase
    .from("projects")
    .insert({
      user_id: user.id,
      name: `${orig.name} (copia)`,
      format: orig.format,
      width_mm: orig.width_mm,
      height_mm: orig.height_mm,
      style: orig.style,
      fabric_id: orig.fabric_id,
      art_type: orig.art_type,
      hoop_label: orig.hoop_label,
      machine: orig.machine,
      colors: orig.colors,
      stitch_count: orig.stitch_count,
      estimated_time_seconds: orig.estimated_time_seconds,
      parent_project_id: orig.id,
      version_number: 1,
      status: "pronta",
    })
    .select("id")
    .single();

  if (error || !nova) redirect(`/matriz/${projectId}?erro=1`);

  revalidatePath("/dashboard");
  redirect(`/matriz/${nova.id}`);
}
