"use client";

import { RadioCard } from "@/components/ui/RadioCard";
import { useCatalogo } from "@/components/CatalogProvider";
import { useWizard } from "@/store/wizard";

export function StepEstilo() {
  const s = useWizard();
  const { estilos } = useCatalogo();

  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Estilo</p>
        <h1 className="text-2xl">Como você quer que fique?</h1>
        <p className="mt-1 text-ink-muted">
          Na dúvida, deixe no automático. O aplicativo escolhe por você.
        </p>
      </div>

      <div className="space-y-2">
        {estilos.map((e) => (
          <RadioCard
            key={e.id}
            title={e.titulo}
            description={e.descricao}
            selected={s.estilo === e.id}
            onSelect={() => s.set({ estilo: e.id })}
          />
        ))}
      </div>
    </div>
  );
}
