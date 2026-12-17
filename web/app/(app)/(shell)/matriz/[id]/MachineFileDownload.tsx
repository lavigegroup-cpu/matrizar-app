"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { AlertCard } from "@/components/ui/AlertCard";
import { IconDownload } from "@/components/ui/Icon";
import {
  gerarArquivoMaquina,
  type ResultadoMaquina,
} from "./machine-file-actions";

export function MachineFileDownload({
  projectId,
  formato,
}: {
  projectId: string;
  formato: string;
}) {
  const [estado, setEstado] = useState<"idle" | "gerando" | "pronto" | "erro">(
    "idle",
  );
  const [res, setRes] = useState<ResultadoMaquina | null>(null);

  async function baixar() {
    setEstado("gerando");
    const r = await gerarArquivoMaquina(projectId);
    setRes(r);
    setEstado(r.ok ? "pronto" : "erro");
  }

  if (estado === "pronto" && res?.ok) {
    return (
      <div className="space-y-2 rounded-card border border-ok-border bg-ok-bg p-4">
        <a
          href={res.url}
          className="inline-flex min-h-[3rem] w-full items-center justify-center gap-2 rounded-btn bg-ok font-display font-bold text-white"
        >
          <IconDownload className="h-5 w-5" />
          Salvar {res.filename}
        </a>
        <p className="text-xs text-ok-text">
          Salve e transfira para a sua máquina da forma habitual.
        </p>
      </div>
    );
  }

  if (estado === "erro") {
    return (
      <AlertCard
        title="Não conseguimos gerar o arquivo"
        actions={
          <Button size="sm" variant="secondary" onClick={baixar}>
            Tentar de novo
          </Button>
        }
      >
        {res && !res.ok ? res.erro : "Tente novamente em instantes."}
      </AlertCard>
    );
  }

  return (
    <div className="space-y-2">
      <Button size="lg" disabled={estado === "gerando"} onClick={baixar}>
        <IconDownload className="h-5 w-5" />
        {estado === "gerando" ? "Gerando…" : "Baixar minha matriz"}
      </Button>
      <p className="text-center text-sm text-ink-muted">
        {formato.toUpperCase()} · pronto para a sua máquina
      </p>
    </div>
  );
}
