import { PageHeader } from "@/components/ui/PageHeader";
import { AssetPlaceholder } from "@/components/ui/AssetPlaceholder";
import { IconWhatsApp } from "@/components/ui/Icon";

const TOPICOS = [
  {
    q: "Como enviar uma arte?",
    a: "No passo Arte, toque em “escolher uma imagem” (ou tire uma foto). Nomes, monogramas e logos simples funcionam melhor que fotografias.",
    step: "arte" as const,
  },
  {
    q: "Como passar o arquivo para a máquina?",
    a: "Ao tocar em “Baixar minha matriz”, o arquivo vai para a pasta de downloads do aparelho. De lá você transfere para o pen drive ou cartão da máquina.",
    step: "maquina" as const,
  },
  {
    q: "Qual formato a minha máquina usa?",
    a: "Costuma estar no manual. Brother e Bernina usam PES, Janome usa JEF, industriais e várias outras leem DST. Na dúvida, escolha pela marca e modelo.",
    step: "maquina" as const,
  },
  {
    q: "Como escolher o tecido?",
    a: "Escolha a opção mais parecida com a peça onde vai bordar (toalha, malha, jeans…). O tecido ajusta a preparação da matriz automaticamente.",
    step: "tecido" as const,
  },
  {
    q: "A minha arte não ficou boa.",
    a: "Abra a matriz e use “Nova versão” para ajustar tecido, tamanho, cores ou estilo sem perder a original. Teste sempre em um retalho antes da peça final.",
    step: "previa" as const,
  },
  {
    q: "Posso cancelar?",
    a: "Pode, quando quiser. Nos primeiros 7 dias você ainda tem reembolso total por lei (art. 49 do CDC). É só falar no WhatsApp.",
    step: "tamanho" as const,
  },
];

export default function AjudaPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Suporte"
        title="Como podemos ajudar?"
        subtitle="Não achou o que procurava? Chama a gente no WhatsApp."
      />

      <div className="grid gap-3 sm:grid-cols-2">
        {TOPICOS.map((t) => (
          <article
            key={t.q}
            className="flex gap-3 rounded-card border border-line bg-card p-4 shadow-card"
          >
            <div className="h-12 w-12 shrink-0 overflow-hidden rounded-field">
              <AssetPlaceholder label="" step={t.step} ratio="1/1" className="!p-0" />
            </div>
            <div>
              <h3 className="text-[15px] font-bold">{t.q}</h3>
              <p className="mt-1 text-sm text-ink-muted">{t.a}</p>
            </div>
          </article>
        ))}
      </div>

      <div className="flex flex-col items-center gap-3 rounded-card border border-line bg-sand p-6 text-center">
        <p className="font-display font-bold text-ink">Ainda com dúvida?</p>
        <a
          href="https://example.com/suporte?text=Oi!%20Preciso%20de%20ajuda%20com%20a%20Matrizar."
          target="_blank"
          rel="noopener"
          className="inline-flex min-h-[3rem] items-center gap-2 rounded-btn bg-wa px-6 font-display font-bold text-white hover:bg-wa-dark"
        >
          <IconWhatsApp className="h-5 w-5" />
          Falar no WhatsApp
        </a>
      </div>
    </div>
  );
}
