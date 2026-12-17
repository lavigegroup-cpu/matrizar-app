/** Formatacao em pt-BR para numeros, medidas, datas e nomes de arquivo. */

export function cm(value: number): string {
  const rounded = Math.round(value * 10) / 10;
  return `${rounded.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} cm`;
}

export function dimensoes(width: number, height: number): string {
  return `${cm(width)} × ${cm(height)}`.replace(/ cm ×/, " ×");
}

export function pontos(n: number): string {
  return `${n.toLocaleString("pt-BR")} pontos`;
}

export function cores(n: number): string {
  return n === 1 ? "1 cor" : `${n} cores`;
}

export function minutosEstimados(segundos: number): string {
  const min = Math.max(1, Math.round(segundos / 60));
  return `aproximadamente ${min} min`;
}

export function dataRelativa(iso: string): string {
  const d = new Date(iso);
  const hoje = new Date();
  const umDia = 86_400_000;
  const diff = Math.floor(
    (Date.UTC(hoje.getFullYear(), hoje.getMonth(), hoje.getDate()) -
      Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())) /
      umDia,
  );
  if (diff <= 0) return "Criada hoje";
  if (diff === 1) return "Criada ontem";
  if (diff < 7) return `Criada ha ${diff} dias`;
  return `Criada em ${d.toLocaleDateString("pt-BR")}`;
}

export function nomeArquivo(nome: string, w: number, h: number, formato: string): string {
  const slug = nome
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  const w1 = Math.round(w);
  const h1 = Math.round(h);
  return `${slug || "matriz"}-${w1}x${h1}.${formato.toLowerCase()}`;
}
