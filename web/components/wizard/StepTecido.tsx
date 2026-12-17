"use client";

import { useState } from "react";
import { TextInput } from "@/components/ui/Field";
import { RadioCard } from "@/components/ui/RadioCard";
import { useCatalogo } from "@/components/CatalogProvider";
import { useWizard } from "@/store/wizard";

export function StepTecido() {
  const s = useWizard();
  const { tecidos } = useCatalogo();
  const [busca, setBusca] = useState("");
  const mostrarBusca = s.tecidoId === "outro";

  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Tecido</p>
        <h1 className="text-2xl">Onde você vai bordar?</h1>
        <p className="mt-1 text-ink-muted">
          Escolha a opção mais parecida. Isso ajusta a matriz automaticamente.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 sm:gap-3">
        {tecidos.map((t) => (
          <RadioCard
            key={t.id}
            emoji={t.emoji}
            title={t.nome}
            selected={s.tecidoId === t.id}
            onSelect={() => s.set({ tecidoId: t.id })}
          />
        ))}
      </div>

      {mostrarBusca && (
        <TextInput
          placeholder="Descreva o material (ex.: nylon, sarja, tricoline)…"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
        />
      )}
    </div>
  );
}
