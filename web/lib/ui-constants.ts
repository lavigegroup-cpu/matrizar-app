import type { Formato } from "@/lib/types";

/** Constantes puramente de interface (nao vem do banco). */

export const tamanhosRapidos = [5, 8, 10, 12] as const;

export const formatosDisponiveis: { id: Formato; rotulo: string }[] = [
  { id: "PES", rotulo: "PES (Brother, Bernina, Babylock)" },
  { id: "DST", rotulo: "DST (Tajima, universal)" },
  { id: "JEF", rotulo: "JEF (Janome)" },
  { id: "VP3", rotulo: "VP3 (Husqvarna Viking, Pfaff)" },
  { id: "EXP", rotulo: "EXP (Melco, Bernina)" },
  { id: "XXX", rotulo: "XXX (Singer)" },
  { id: "PEC", rotulo: "PEC (Brother)" },
];

export const etapasProcessamento = [
  "Preparando sua imagem",
  "Identificando os detalhes",
  "Adaptando ao tecido",
  "Criando os pontos",
  "Finalizando a matriz",
];

export const tiposArte: { id: import("@/lib/types").TipoArte; titulo: string }[] = [
  { id: "nome", titulo: "Nome ou frase" },
  { id: "logo", titulo: "Logo" },
  { id: "desenho", titulo: "Desenho simples" },
  { id: "ilustracao", titulo: "Ilustracao" },
  { id: "outro", titulo: "Outro" },
];
