/**
 * Design tokens Matrizar — v1. Fonte de verdade: matrizar.vercel.app (site oficial).
 * Ver docs/design-system.md. Nao hardcode cor/raio/sombra em componente — importe daqui
 * ou use as classes Tailwind derivadas destes valores.
 */

export const color = {
  bg: "#F7F3EC",
  sand: "#F0E9DD",
  card: "#FFFFFF",
  line: "#E4DBCB",
  ink: "#1E1A17",
  body: "#403A34",
  muted: "#6E655A",

  red: "#CE1A1A",
  redDark: "#A11313",
  redTint: "#FBE9E7",

  ok: "#2E7D32",
  okBg: "#EAF3EA",
  okBorder: "#CBE3CB",
  okText: "#2C5A31",

  wa: "#25D366",
  waDark: "#1EBE5A",

  /** Cores funcionais por etapa. Uso: icone, badge, borda, faixa, fundo suave, ilustracao.
   *  NUNCA como cor de texto corrido nem como 2o botao primario. O vermelho e a unica acao. */
  step: {
    arte: { tint: "#F6E7DF", solid: "#B5654A", text: "#7A3F2C" },
    tecido: { tint: "#E7EDDF", solid: "#7C8C6B", text: "#455138" },
    tamanho: { tint: "#F3E7CC", solid: "#C6A15B", text: "#6E5626" },
    maquina: { tint: "#DDE9E7", solid: "#2B6464", text: "#1D4443" },
    estilo: { tint: "#F4E2DA", solid: "#C27C63", text: "#7A3F2C" },
    previa: { tint: "#F0E1DE", solid: "#8A2E2E", text: "#5B1A17" },
  },
} as const;

export const radius = {
  tag: "8px",
  field: "12px",
  btn: "14px",
  card: "16px",
  cardLg: "18px",
  pill: "9999px",
} as const;

export const shadow = {
  card: "0 1px 3px rgba(30,26,23,.06), 0 8px 24px rgba(30,26,23,.05)",
  primary: "0 6px 18px rgba(206,26,26,.28)",
  feature: "0 14px 40px rgba(206,26,26,.16)",
  modal: "0 24px 60px rgba(30,26,23,.35)",
  lift: "0 12px 30px rgba(30,26,23,.10)",
} as const;

export const font = {
  display: '"Plus Jakarta Sans", var(--font-fallback)',
  text: '"Inter", var(--font-fallback)',
} as const;

export const space = [4, 8, 10, 12, 16, 18, 20, 24, 32, 44, 48, 56, 84] as const;

export const buttonHeight = { sm: 36, md: 44, lg: 54 } as const;
export const iconSize = { sm: 20, md: 24 } as const;

/** Rotulo humano + cor por status. NUNCA expor status interno cru na UI normal. */
export type StatusUI =
  | "rascunho"
  | "processando"
  | "preparando"
  | "previa"
  | "ajuste"
  | "pronta";

export const statusUI: Record<
  StatusUI,
  { rotulo: string; classe: string }
> = {
  rascunho: { rotulo: "Rascunho", classe: "bg-[#EDE7DE] text-[#5C5346] border-[#E0D6C6]" },
  processando: { rotulo: "Processando", classe: "bg-step-tamanho-tint text-step-tamanho-text border-[#E6D3AC]" },
  preparando: { rotulo: "Preparando", classe: "bg-step-maquina-tint text-step-maquina-text border-[#C4DBD8]" },
  previa: { rotulo: "Prévia pronta", classe: "bg-step-tecido-tint text-step-tecido-text border-[#D3E0C6]" },
  ajuste: { rotulo: "Precisa de ajuste", classe: "bg-red-tint text-red border-red/25" },
  pronta: { rotulo: "Pronta", classe: "bg-ok-bg text-ok-text border-ok-border" },
};

/** Mapeia o status interno de Matriz para o status de UI. */
export function statusMatrizToUI(
  s: "rascunho" | "processando" | "pronta" | "erro",
): StatusUI {
  if (s === "rascunho") return "rascunho";
  if (s === "processando") return "processando";
  if (s === "erro") return "ajuste";
  return "previa";
}
