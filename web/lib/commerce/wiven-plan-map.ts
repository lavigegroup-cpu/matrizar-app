/**
 * Mapa central OFERTA WIVEN -> PLANO INTERNO.
 * Deriva dos planos que já existem no projeto (enum `billing_period`:
 * mensal | semestral | anual). NÃO inventa duração/preço.
 * Oferta desconhecida -> null (audit `unknown_offer`, sem plano arbitrário).
 */
export type PlanKey = "mensal" | "semestral" | "anual";

/** offers reais do produto Matrizar (site/index.html). */
export const WIVEN_OFFER_TO_PLAN: Record<string, PlanKey> = {
  JXBHIKX: "mensal",
  QC4D718: "semestral",
  L0IPGAS: "anual",
};

/**
 * IDs aceitos como "produto Matrizar".
 * - `cmtg6xlpv0pyc01o71c9t82ld` = `orderItems[].product.id` REAL observado no
 *   webhook de produção (1a compra, 2026-09-03). Esta e' a fonte de verdade.
 * - `cmtg6xlqg0pyd01o7qhwl2wpp` = id do path da `checkoutUrl` — NAO e' o mesmo
 *   identificador; mantido so por compatibilidade/configuracao.
 * - `WIVEN_MATRIZAR_PRODUCT_IDS` (env) permite adicionar outros sem tocar no codigo.
 */
export const MATRIZAR_PRODUCT_IDS: readonly string[] = [
  "cmtg6xlpv0pyc01o71c9t82ld",
  "cmtg6xlqg0pyd01o7qhwl2wpp",
  ...(process.env.WIVEN_MATRIZAR_PRODUCT_IDS ?? "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean),
];

export function planForOffer(offerCode: string | null | undefined): PlanKey | null {
  if (!offerCode) return null;
  return WIVEN_OFFER_TO_PLAN[offerCode] ?? null;
}

export function isMatrizarProduct(id: string | null | undefined): boolean {
  if (!id) return false;
  return MATRIZAR_PRODUCT_IDS.includes(id);
}
