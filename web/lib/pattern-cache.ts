import { createHash } from "node:crypto";

/**
 * Chave de cache do pattern (lado web). Se nada disto mudou, nao reconstruimos:
 *   checksum da arte processada + dimensoes fisicas + tecido + estilo + versao de preset.
 * Mudar tecido/tamanho NAO reprocessa a imagem — so recalcula o pattern se a chave mudar.
 */
export function patternCacheKey(input: {
  processedChecksum: string | null;
  widthMm: number;
  heightMm: number;
  fabric: string | null;
  style: string | null;
  presetVersion: number | null;
}): string {
  const partes = [
    "v7-simulation", // salt da versao do motor de bordado (forca 1 rebuild)
    input.processedChecksum ?? "",
    Math.round(input.widthMm * 1000) / 1000,
    Math.round(input.heightMm * 1000) / 1000,
    input.fabric ?? "",
    input.style ?? "",
    input.presetVersion ?? 0,
  ].join("|");
  return createHash("sha256").update(partes).digest("hex");
}

/** "13 × 18 cm" / "12,6 x 11 cm" -> [126, 180] (mm). */
export function bastidorParaMm(rotulo: string | null): [number, number] | null {
  if (!rotulo) return null;
  const m = rotulo.replace(",", ".").match(/([\d.]+)\s*[x×]\s*([\d.]+)/i);
  if (!m) return null;
  const w = parseFloat(m[1]);
  const h = parseFloat(m[2]);
  if (!isFinite(w) || !isFinite(h)) return null;
  return [Math.round(w * 10), Math.round(h * 10)];
}
