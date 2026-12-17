import type { ResultadoEngine } from "@/lib/engine";

/** Resumo devolvido pelas server actions de arte para a UI do wizard. */
export interface ResumoArte {
  ok: boolean;
  erro?: string;
  projectId: string;
  complexity?: ResultadoEngine["complexity"];
  detectedColors?: number;
  selectedColors?: number;
  recommendedColors?: number;
  suggestedSizes?: number[];
  backgroundRemoved?: boolean;
  simplification?: string;
  regions?: number;
  /** proporção (largura/altura) da arte visível — usada para preservar a proporção no passo Tamanho */
  artworkAspectRatio?: number | null;
  originalUrl?: string | null;
  processedUrl?: string | null;
}
