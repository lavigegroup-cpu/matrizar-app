import { createClient } from "@/lib/supabase/server";
import type { Catalogo, Estilo, Formato } from "@/lib/types";

/** Carrega o catalogo (marcas, modelos, tecidos, estilos) do Supabase. */
export async function getCatalogo(): Promise<Catalogo> {
  const supabase = createClient();

  const [brands, models, formats, hoops, fabrics, styles] = await Promise.all([
    supabase.from("machine_brands").select("id,name,sort").order("sort"),
    supabase.from("machine_models").select("id,brand_id,name,verified"),
    supabase.from("machine_model_formats").select("model_id,format"),
    supabase.from("machine_model_hoops").select("model_id,width_mm,height_mm,label"),
    supabase.from("fabrics").select("id,name,emoji,internal_note,sort").order("sort"),
    supabase.from("embroidery_styles").select("id,title,description,sort").order("sort"),
  ]);

  const formatosPorModelo = new Map<string, Formato[]>();
  for (const f of formats.data ?? []) {
    const arr = formatosPorModelo.get(f.model_id) ?? [];
    arr.push(f.format as Formato);
    formatosPorModelo.set(f.model_id, arr);
  }

  const bastidoresPorModelo = new Map<
    string,
    { largura: number; altura: number; rotulo: string }[]
  >();
  for (const h of hoops.data ?? []) {
    const arr = bastidoresPorModelo.get(h.model_id) ?? [];
    arr.push({
      largura: Number(h.width_mm) / 10,
      altura: Number(h.height_mm) / 10,
      rotulo: h.label,
    });
    bastidoresPorModelo.set(h.model_id, arr);
  }

  return {
    marcas: (brands.data ?? []).map((b) => ({ id: b.id, nome: b.name })),
    modelos: (models.data ?? []).map((m) => ({
      id: m.id,
      marcaId: m.brand_id,
      nome: m.name,
      verificado: m.verified,
      formatos: formatosPorModelo.get(m.id) ?? [],
      bastidores: bastidoresPorModelo.get(m.id) ?? [],
    })),
    tecidos: (fabrics.data ?? []).map((f) => ({
      id: f.id,
      nome: f.name,
      emoji: f.emoji ?? "",
      notaInterna: f.internal_note ?? "",
    })),
    estilos: (styles.data ?? []).map((s) => ({
      id: s.id as Estilo,
      titulo: s.title,
      descricao: s.description,
    })),
  };
}
