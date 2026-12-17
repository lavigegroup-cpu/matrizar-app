"use client";

import { Field, TextInput } from "@/components/ui/Field";
import { Pill } from "@/components/ui/Pill";
import { MediaFrame } from "@/components/ui/MediaFrame";
import { useCatalogo } from "@/components/CatalogProvider";
import { useWizard } from "@/store/wizard";
import { dimensoes, nomeArquivo } from "@/lib/format";
import type { ResumoArte } from "@/lib/arte-types";

export function StepRevisar() {
  const s = useWizard();
  const { tecidos, estilos, marcas, modelos } = useCatalogo();

  const tecido = tecidos.find((t) => t.id === s.tecidoId);
  const modelo = modelos.find((m) => m.id === s.modeloId);
  const marca = modelo ? marcas.find((b) => b.id === modelo.marcaId) : undefined;
  const estilo = estilos.find((e) => e.id === s.estilo);
  const arte = (s.arteResumo as ResumoArte | null) ?? null;
  const nome =
    s.nomeMatriz.trim() ||
    s.arteNomeArquivo?.replace(/\.[^.]+$/, "") ||
    "Minha matriz";

  const maquina = s.escolherPeloFormato
    ? `Formato ${s.formato}`
    : marca && modelo
      ? `${marca.nome} ${modelo.nome}`
      : "—";

  const chips = [
    tecido?.nome,
    dimensoes(s.larguraCm, s.alturaCm),
    maquina,
    s.formato,
    estilo?.titulo ?? "Automático",
    s.bastidorRotulo ?? "Bastidor automático",
  ].filter(Boolean) as string[];

  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Revisar</p>
        <h1 className="text-2xl">Tudo certo?</h1>
        <p className="mt-1 text-ink-muted">
          Confira e prepare. Você pode voltar e ajustar qualquer passo.
        </p>
      </div>

      <div className="space-y-4 rounded-card border border-line bg-card p-4">
        {arte?.processedUrl ? (
          <MediaFrame padded>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={arte.processedUrl}
              alt="Arte preparada"
              className="mx-auto max-h-56 w-auto"
            />
          </MediaFrame>
        ) : null}

        <div className="flex items-center justify-between gap-3">
          <p className="font-display font-bold text-ink">{nome}</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {chips.map((c, i) => (
            <Pill key={i} className="px-3 py-1 text-xs">
              {c}
            </Pill>
          ))}
        </div>
      </div>

      <Field
        label="Nome da matriz"
        htmlFor="nome"
        hint="Usado no nome do arquivo."
      >
        <TextInput
          id="nome"
          value={s.nomeMatriz}
          placeholder={nome}
          onChange={(e) => s.set({ nomeMatriz: e.target.value })}
        />
      </Field>

      <p className="text-sm text-ink-muted">
        Arquivo:{" "}
        <span className="font-semibold text-ink">
          {nomeArquivo(nome, s.larguraCm, s.alturaCm, s.formato)}
        </span>
      </p>
    </div>
  );
}
