"use client";

import { useMemo, useState } from "react";
import { ButtonLink } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { AssetPlaceholder } from "@/components/ui/AssetPlaceholder";
import { ProjectCard } from "@/components/ProjectCard";
import { IconSearch, IconPlus } from "@/components/ui/Icon";
import { cn } from "@/lib/cn";
import type { Matriz } from "@/lib/types";

type Filtro = "todas" | "prontas" | "rascunhos";

export function ProjetosGrid({
  matrizes,
  tecidoNomePorId,
}: {
  matrizes: Matriz[];
  tecidoNomePorId: Record<string, string>;
}) {
  const [filtro, setFiltro] = useState<Filtro>("todas");
  const [busca, setBusca] = useState("");

  const lista = useMemo(() => {
    let r = [...matrizes].sort(
      (a, b) => +new Date(b.criadaEm) - +new Date(a.criadaEm),
    );
    if (filtro === "prontas") r = r.filter((m) => m.status === "pronta");
    if (filtro === "rascunhos") r = r.filter((m) => m.status === "rascunho");
    const q = busca.trim().toLowerCase();
    if (q) r = r.filter((m) => m.nome.toLowerCase().includes(q));
    return r;
  }, [matrizes, filtro, busca]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        {(
          [
            ["todas", "Todas"],
            ["prontas", "Prontas"],
            ["rascunhos", "Rascunhos"],
          ] as [Filtro, string][]
        ).map(([f, label]) => (
          <button
            key={f}
            onClick={() => setFiltro(f)}
            className={cn(
              "rounded-pill border px-4 py-2 text-sm font-semibold",
              filtro === f
                ? "border-red bg-red text-white"
                : "border-line bg-card text-ink-muted",
            )}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="relative">
        <IconSearch className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-muted" />
        <input
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Buscar projeto…"
          aria-label="Buscar projeto"
          className="w-full rounded-field border border-line bg-card py-3 pl-10 pr-4 text-base focus:border-red focus:outline-none"
        />
      </div>

      {matrizes.length === 0 ? (
        <EmptyState
          title="Nenhuma matriz ainda"
          description="Sua primeira matriz começa com uma imagem: um nome, um monograma ou um logo."
          illustration={
            <AssetPlaceholder label="Bastidor vazio + linha" step="previa" ratio="4/3" />
          }
          action={
            <ButtonLink href="/nova-matriz" size="lg" block={false}>
              <IconPlus /> Criar minha primeira matriz
            </ButtonLink>
          }
        />
      ) : lista.length === 0 ? (
        <p className="rounded-card border border-line bg-card p-6 text-center text-ink-muted">
          Nenhum projeto encontrado.
        </p>
      ) : (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
          {lista.map((m) => (
            <ProjectCard
              key={m.id}
              m={m}
              tecidoNome={m.tecidoId ? tecidoNomePorId[m.tecidoId] : null}
            />
          ))}
        </div>
      )}
    </div>
  );
}
