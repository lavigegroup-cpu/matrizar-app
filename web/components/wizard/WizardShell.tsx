"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { cn } from "@/lib/cn";
import { Button } from "@/components/ui/Button";
import { IconArrowLeft, IconArrowRight, IconThread } from "@/components/ui/Icon";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { StitchLoader } from "@/components/ui/StitchLoader";
import { etapasProcessamento } from "@/lib/ui-constants";
import type { Formato } from "@/lib/types";
import { gerarMatriz } from "@/app/(app)/actions";
import { PASSOS, useWizard } from "@/store/wizard";
import { StepArte } from "./StepArte";
import { StepTecido } from "./StepTecido";
import { StepTamanho } from "./StepTamanho";
import { StepMaquina, maquinaCompleta } from "./StepMaquina";
import { StepEstilo } from "./StepEstilo";
import { StepRevisar } from "./StepRevisar";

const STEP_TINT = [
  "bg-step-arte-tint",
  "bg-step-tecido-tint",
  "bg-step-tamanho-tint",
  "bg-step-maquina-tint",
  "bg-step-estilo-tint",
  "bg-step-previa-tint",
];

export function WizardShell({
  formatoPadrao,
  modeloIdPadrao,
}: {
  formatoPadrao: Formato;
  modeloIdPadrao: string | null;
}) {
  const s = useWizard();
  const [montado, setMontado] = useState(false);
  const [proc, setProc] = useState<"idle" | "enviando" | "falhou">("idle");
  const [etapaProc, setEtapaProc] = useState(0);
  const ultimaFd = useRef<FormData | null>(null);

  useEffect(() => {
    s.iniciar({ formato: formatoPadrao as never, modeloId: modeloIdPadrao });
    setMontado(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Enquanto a requisição está pendente, o texto CICLA (progresso indeterminado).
  // Nunca marca tudo como concluído; nunca espera para começar a requisição.
  useEffect(() => {
    if (proc !== "enviando") return;
    const timer = setInterval(() => {
      setEtapaProc((e) => (e + 1) % etapasProcessamento.length);
    }, 1100);
    return () => clearInterval(timer);
  }, [proc]);

  function montarFd(): FormData {
    const nome =
      s.nomeMatriz.trim() ||
      s.arteNomeArquivo?.replace(/\.[^.]+$/, "") ||
      "Minha matriz";
    const fd = new FormData();
    if (s.projectId) fd.set("projectId", s.projectId);
    fd.set("nome", nome);
    fd.set("larguraCm", String(s.larguraCm));
    fd.set("alturaCm", String(s.alturaCm));
    fd.set("formato", s.formato);
    fd.set("estilo", s.estilo);
    fd.set("tecidoId", s.tecidoId ?? "");
    fd.set("tipoArte", (s.tipoArte ?? s.tipoArteDetectado) ?? "");
    fd.set("bastidorRotulo", s.bastidorRotulo ?? "");
    fd.set("modeloId", s.modeloId ?? "");
    fd.set("escolherPeloFormato", s.escolherPeloFormato ? "1" : "");
    return fd;
  }

  async function enviar(retryFd?: FormData) {
    const fd = retryFd ?? montarFd();
    ultimaFd.current = fd;
    setEtapaProc(0);
    setProc("enviando");
    try {
      // chamada IMEDIATA — sem timer antes.
      await gerarMatriz(fd);
    } catch (e: unknown) {
      // gerarMatriz encerra sempre com redirect() (sucesso -> /matriz/:id?nova=1,
      // falha de DB -> /nova-matriz?erro=1). redirect() lança NEXT_REDIRECT:
      // deixamos propagar para a navegação acontecer.
      const digest =
        typeof e === "object" && e && "digest" in e
          ? String((e as { digest?: unknown }).digest)
          : "";
      if (digest.startsWith("NEXT_REDIRECT")) throw e;
      // exceção real (rede/servidor fora): estado honesto, sem spinner infinito.
      setProc("falhou");
    }
  }

  if (!montado) {
    return (
      <div className="py-16 text-center text-ink-muted">Carregando…</div>
    );
  }

  if (proc === "enviando") {
    return (
      <div className="flex min-h-[70vh] flex-col items-center justify-center gap-6 py-10 text-center">
        <StitchLoader />
        <h1 className="text-xl font-bold">Preparando a sua matriz…</h1>
        <ul className="w-full max-w-sm space-y-2 text-left" aria-live="polite">
          {etapasProcessamento.map((t, i) => (
            <li
              key={t}
              className={cn(
                "flex items-center gap-3 rounded-card border border-line bg-card p-3.5 text-[15px] transition-opacity",
                i === etapaProc ? "font-semibold text-ink" : "text-ink-muted opacity-60",
              )}
            >
              <span
                className={cn(
                  "flex h-2.5 w-2.5 shrink-0 rounded-full",
                  i === etapaProc ? "bg-red" : "bg-line",
                )}
              />
              {t}
              {i === etapaProc ? "…" : ""}
            </li>
          ))}
        </ul>
        <p className="text-sm text-ink-muted">
          Estamos adaptando ao seu tecido e preparando os pontos.
        </p>
      </div>
    );
  }

  if (proc === "falhou") {
    return (
      <div className="flex min-h-[60vh] flex-col items-center justify-center gap-5 py-10 text-center">
        <span className="flex h-14 w-14 items-center justify-center rounded-field bg-red-tint text-red">
          <IconThread className="h-7 w-7" />
        </span>
        <div className="space-y-1">
          <h1 className="text-xl font-bold">Não deu certo desta vez.</h1>
          <p className="text-[15px] text-ink-muted">
            Pode ter sido a conexão. Você pode tentar de novo ou voltar e trocar a arte.
          </p>
        </div>
        <div className="flex w-full max-w-sm flex-col gap-3 sm:flex-row">
          <Button
            size="lg"
            onClick={() => enviar(ultimaFd.current ?? undefined)}
          >
            Tentar novamente
          </Button>
          <Button
            size="lg"
            variant="secondary"
            onClick={() => {
              setProc("idle");
              s.set({ passo: 0 });
            }}
          >
            Trocar arte
          </Button>
        </div>
      </div>
    );
  }

  const podeAvancar = (() => {
    switch (s.passo) {
      case 0:
        return s.arteProcessada;
      case 1:
        return !!s.tecidoId;
      case 2:
        return s.larguraCm > 0 && s.alturaCm > 0;
      case 3:
        return maquinaCompleta();
      default:
        return true;
    }
  })();

  const ultimo = s.passo === PASSOS.length - 1;

  return (
    <div className="pb-[calc(7rem+env(safe-area-inset-bottom))] lg:pb-0">
      <div className="mb-4 flex items-center gap-3">
        {s.passo === 0 ? (
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1 text-sm font-semibold text-ink-muted"
          >
            <IconArrowLeft className="h-4 w-4" />
            Sair
          </Link>
        ) : (
          <button
            onClick={s.voltar}
            className="inline-flex items-center gap-1 text-sm font-semibold text-ink"
          >
            <IconArrowLeft className="h-4 w-4" />
            Voltar
          </button>
        )}
      </div>

      <div className="mb-5">
        <ProgressBar steps={PASSOS as unknown as string[]} current={s.passo} />
      </div>

      <div
        className={`animate-rise-in rounded-2xl border border-black/[0.05] p-5 sm:p-6 ${STEP_TINT[s.passo]}`}
      >
        <div className="rounded-card bg-card/70 p-4 sm:p-5">
          {s.passo === 0 && <StepArte formatoPadrao={formatoPadrao} />}
          {s.passo === 1 && <StepTecido />}
          {s.passo === 2 && <StepTamanho />}
          {s.passo === 3 && <StepMaquina modeloIdPadrao={modeloIdPadrao} />}
          {s.passo === 4 && <StepEstilo />}
          {s.passo === 5 && <StepRevisar />}
        </div>
      </div>

      {/* CTA — fixa no mobile, inline no desktop */}
      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-bg/95 p-4 pb-[calc(1rem+env(safe-area-inset-bottom))] backdrop-blur lg:static lg:mt-6 lg:border-0 lg:bg-transparent lg:p-0">
        <div className="mx-auto max-w-3xl px-1 lg:px-0">
          {ultimo ? (
            <Button size="lg" onClick={() => enviar()}>
              <IconThread className="h-5 w-5" />
              Preparar minha matriz
            </Button>
          ) : (
            <Button size="lg" disabled={!podeAvancar} onClick={s.proximo}>
              Continuar
              <IconArrowRight />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
