"use client";

import { useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";
import { IconCamera, IconWarning, IconArt } from "@/components/ui/Icon";
import { RadioCard } from "@/components/ui/RadioCard";
import { MediaFrame } from "@/components/ui/MediaFrame";
import { StitchLoader, StepChecklist } from "@/components/ui/StitchLoader";
import { AlertCard } from "@/components/ui/AlertCard";
import { cn } from "@/lib/cn";
import { tiposArte } from "@/lib/ui-constants";
import type { Formato } from "@/lib/types";
import { useWizard } from "@/store/wizard";
import type { ResumoArte } from "@/lib/arte-types";
import {
  criarRascunho,
  enviarArte,
  reprocessarArte,
} from "@/app/(app)/nova-matriz/arte-actions";

type Fase = "upload" | "processando" | "revisao";

const ETAPAS = [
  "Preparando sua imagem",
  "Identificando as cores",
  "Separando os detalhes",
  "Finalizando",
];

const rotuloComplexidade: Record<string, string> = {
  simple: "Arte simples",
  medium: "Alguns detalhes",
  complex: "Muitos detalhes",
  photo_like: "Parece uma fotografia",
};

/** Enum técnico de simplificação -> linguagem de resultado. */
const NIVEL_DETALHE: Record<string, string> = {
  auto: "automático",
  leve: "leve",
  recomendada: "equilibrado",
  forte: "forte",
};
const TIPOS_ACEITOS = ["image/png", "image/jpeg", "image/webp"];
const ERRO_PROCESSAR =
  "Não conseguimos preparar essa arte. Tente uma imagem com fundo mais limpo ou menos detalhes.";

export function StepArte({ formatoPadrao }: { formatoPadrao: Formato }) {
  const s = useWizard();
  const inputRef = useRef<HTMLInputElement>(null);
  const arquivoRef = useRef<File | null>(null);

  const [fase, setFase] = useState<Fase>(s.arteProcessada ? "revisao" : "upload");
  const [previewLocal, setPreviewLocal] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [resumo, setResumo] = useState<ResumoArte | null>(
    (s.arteResumo as ResumoArte | null) ?? null,
  );
  const [verProcessada, setVerProcessada] = useState(true);
  const [ajustando, setAjustando] = useState(false);
  const [etapa, setEtapa] = useState(0);
  const [arrastando, setArrastando] = useState(false);

  /** Ajusta a proporção do passo Tamanho para a proporção real da arte. */
  function aplicarProporcaoDaArte(aspect: number | null | undefined) {
    if (!aspect || !isFinite(aspect) || aspect <= 0) return;
    const proporcao = 1 / aspect; // store guarda altura/largura
    const alturaCm = Math.round(s.larguraCm * proporcao * 10) / 10;
    s.set({ proporcao, manterProporcao: true, alturaCm });
  }

  function escolher(file: File | undefined | null) {
    if (!file) return;
    if (!TIPOS_ACEITOS.includes(file.type)) {
      setErro("Envie uma imagem PNG, JPG ou WEBP.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setErro("A imagem passa de 10 MB. Envie uma menor.");
      return;
    }
    arquivoRef.current = file;
    setPreviewLocal(URL.createObjectURL(file));
    s.set({ arteNomeArquivo: file.name, arteProcessada: false });
    setErro(null);
  }

  function aoSoltar(e: React.DragEvent) {
    e.preventDefault();
    setArrastando(false);
    escolher(e.dataTransfer?.files?.[0]);
  }

  async function animar(promessa: Promise<ResumoArte>): Promise<ResumoArte> {
    setFase("processando");
    setEtapa(0);
    const timer = setInterval(
      () => setEtapa((e) => Math.min(e + 1, ETAPAS.length - 1)),
      650,
    );
    try {
      return await promessa;
    } finally {
      clearInterval(timer);
    }
  }

  async function enviar() {
    const file = arquivoRef.current;
    if (!file) return;
    setErro(null);
    try {
      let pid = s.projectId;
      if (!pid) {
        pid = await criarRascunho(formatoPadrao);
        s.set({ projectId: pid });
      }
      const fd = new FormData();
      fd.set("file", file);
      const r = await animar(enviarArte(pid, fd));
      if (!r.ok) {
        setErro(r.erro ?? ERRO_PROCESSAR);
        setFase("upload");
        return;
      }
      setResumo(r);
      s.set({
        arteResumo: r,
        arteProcessada: true,
        arteFundoRemovido: !!r.backgroundRemoved,
      });
      aplicarProporcaoDaArte(r.artworkAspectRatio);
      setFase("revisao");
    } catch {
      setErro(ERRO_PROCESSAR);
      setFase("upload");
    }
  }

  async function reaplicar(patch: {
    removerFundo?: boolean | null;
    cores?: number | null;
    simplificacao?: typeof s.optSimplificacao;
  }) {
    if (!s.projectId) return;
    const removerFundo =
      patch.removerFundo !== undefined ? patch.removerFundo : s.optRemoverFundo;
    const cores = patch.cores !== undefined ? patch.cores : s.optCores;
    const simplificacao = patch.simplificacao ?? s.optSimplificacao;
    s.set({
      optRemoverFundo: removerFundo,
      optCores: cores,
      optSimplificacao: simplificacao,
    });
    setErro(null);
    try {
      const r = await animar(
        reprocessarArte(s.projectId, {
          removeBackground: removerFundo,
          targetColors: cores,
          simplification: simplificacao,
        }),
      );
      if (!r.ok) {
        setErro(r.erro ?? "Não foi possível refazer o preparo. Tente de novo.");
      } else {
        setResumo(r);
        s.set({ arteResumo: r, arteFundoRemovido: !!r.backgroundRemoved });
        aplicarProporcaoDaArte(r.artworkAspectRatio);
      }
    } catch {
      setErro("Não foi possível refazer o preparo. Tente de novo.");
    }
    setFase("revisao");
  }

  // ---------------------------------------------------------------- UPLOAD
  if (fase === "upload") {
    return (
      <div className="space-y-5">
        <div>
          <h1 className="text-2xl">Qual arte você quer bordar?</h1>
          <p className="mt-1 text-ink-muted">
            Use uma imagem clara, de preferência com fundo simples.
          </p>
        </div>

        <input
          ref={inputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp"
          className="sr-only"
          onChange={(e) => escolher(e.target.files?.[0])}
        />

        {erro ? (
          <p className="flex items-start gap-2 rounded-xl bg-terracota-soft/50 p-3 text-sm text-terracota-dark">
            <IconWarning className="mt-0.5" />
            {erro}
          </p>
        ) : null}

        {!previewLocal ? (
          <button
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setArrastando(true);
            }}
            onDragLeave={() => setArrastando(false)}
            onDrop={aoSoltar}
            className={cn(
              "flex w-full flex-col items-center gap-2 rounded-2xl border-2 border-dashed py-14 text-step-arte-text transition-colors",
              arrastando
                ? "border-red bg-red-tint"
                : "border-step-arte-solid/40 bg-step-arte-tint/60",
            )}
          >
            <span className="flex h-14 w-14 items-center justify-center rounded-field bg-card text-step-arte-solid">
              <IconArt className="h-7 w-7" />
            </span>
            <span className="mt-1 font-display text-base font-bold text-ink">
              {arrastando ? "Solte a imagem aqui" : "Arraste a sua arte aqui"}
            </span>
            <span className="text-sm">
              ou <span className="font-semibold text-red">escolha uma imagem</span>
            </span>
            <span className="text-xs opacity-80">
              PNG · JPG · WEBP — ou tire uma foto
            </span>
          </button>
        ) : (
          <div className="space-y-4">
            <MediaFrame padded>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={previewLocal}
                alt="Arte enviada"
                className="mx-auto max-h-80 w-auto"
              />
            </MediaFrame>
            <div className="grid grid-cols-2 gap-3">
              <Button size="md" variant="secondary" onClick={() => inputRef.current?.click()}>
                Trocar imagem
              </Button>
              <Button size="md" onClick={enviar}>
                Continuar
              </Button>
            </div>
          </div>
        )}

        {previewLocal && (
          <div>
            <p className="mb-2 text-sm font-semibold text-ink">É um…</p>
            <div className="flex flex-wrap gap-2">
              {tiposArte.map((t) => {
                const sel = (s.tipoArte ?? s.tipoArteDetectado) === t.id;
                return (
                  <button
                    key={t.id}
                    onClick={() => s.set({ tipoArte: t.id })}
                    className={cn(
                      "rounded-pill border px-3.5 py-2 text-sm font-semibold",
                      sel
                        ? "border-red bg-red text-white"
                        : "border-line bg-card text-ink-muted",
                    )}
                  >
                    {t.titulo}
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>
    );
  }

  // ------------------------------------------------------------ PROCESSANDO
  if (fase === "processando") {
    return (
      <div className="flex flex-col items-center gap-5 py-8 text-center">
        <StitchLoader />
        <h1 className="text-lg font-bold">Preparando a sua arte…</h1>
        <div className="w-full max-w-sm text-left">
          <StepChecklist steps={ETAPAS} current={etapa} />
        </div>
      </div>
    );
  }

  // --------------------------------------------------------------- REVISAO
  const r = resumo;
  const muitosDetalhes = r?.complexity === "complex" || r?.complexity === "photo_like";

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl">Confira sua arte</h1>
        <p className="mt-1 text-ink-muted">
          E assim que ela vai ser preparada para o bordado.
        </p>
      </div>

      {erro ? <AlertCard title="Não conseguimos preparar essa arte">{erro}</AlertCard> : null}

      <div className="inline-flex rounded-pill border border-line bg-card p-1">
        {(["Processada", "Original"] as const).map((op) => {
          const proc = op === "Processada";
          const label = proc ? "Arte preparada" : "Arte original";
          return (
            <button
              key={op}
              onClick={() => setVerProcessada(proc)}
              className={cn(
                "rounded-pill px-4 py-2 text-sm font-semibold transition-colors",
                verProcessada === proc
                  ? "bg-red text-white"
                  : "text-ink-muted",
              )}
            >
              {label}
            </button>
          );
        })}
      </div>

      <MediaFrame padded>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={
            (verProcessada ? r?.processedUrl : r?.originalUrl) ??
            previewLocal ??
            ""
          }
          alt={verProcessada ? "Arte preparada" : "Arte original"}
          className="mx-auto max-h-80 w-auto"
        />
      </MediaFrame>

      {r ? (
        <div className="flex flex-wrap gap-2">
          <span className="rounded-pill border border-line bg-card px-3 py-1 text-xs font-medium text-body">
            {r.selectedColors} {r.selectedColors === 1 ? "cor" : "cores"}
          </span>
          <span className="rounded-pill border border-line bg-card px-3 py-1 text-xs font-medium text-body">
            {r.backgroundRemoved ? "Fundo removido" : "Fundo mantido"}
          </span>
          <span className="rounded-pill border border-line bg-card px-3 py-1 text-xs font-medium text-body">
            Nível de detalhe: {NIVEL_DETALHE[r.simplification ?? ""] ?? r.simplification}
          </span>
          {rotuloComplexidade[r.complexity ?? ""] ? (
            <span className="rounded-pill border border-line bg-card px-3 py-1 text-xs font-medium text-body">
              {rotuloComplexidade[r.complexity ?? ""]}
            </span>
          ) : null}
        </div>
      ) : null}

      {muitosDetalhes && !ajustando ? (
        <AlertCard
          tone="info"
          title="Essa imagem tem muitos detalhes"
          actions={
            <Button
              size="sm"
              variant="secondary"
              onClick={() => reaplicar({ simplificacao: "forte" })}
            >
              Simplificar automaticamente
            </Button>
          }
        >
          Para bordar melhor, podemos deixá-la mais simples.
        </AlertCard>
      ) : null}

      {!ajustando ? (
        <div className="grid grid-cols-2 gap-3">
          <Button size="md" variant="secondary" onClick={() => setAjustando(true)}>
            Ajustar
          </Button>
          <Button size="md" onClick={() => s.set({ arteProcessada: true })}>
            Está ótima
          </Button>
        </div>
      ) : (
        <div className="space-y-4 rounded-2xl border border-line bg-white p-4">
          <div className="space-y-2">
            <p className="text-sm font-semibold">Fundo</p>
            <div className="flex gap-2">
              <Button
                size="md"
                variant={s.optRemoverFundo === true ? "primary" : "secondary"}
                onClick={() => reaplicar({ removerFundo: true })}
              >
                Remover
              </Button>
              <Button
                size="md"
                variant={s.optRemoverFundo === false ? "primary" : "secondary"}
                onClick={() => reaplicar({ removerFundo: false })}
              >
                Manter
              </Button>
            </div>
          </div>

          {r?.suggestedSizes?.length ? (
            <div className="space-y-2">
              <p className="text-sm font-semibold">Numero de cores</p>
              <div className="flex flex-wrap gap-2">
                {r.suggestedSizes.map((n) => (
                  <button
                    key={n}
                    onClick={() => reaplicar({ cores: n })}
                    className={cn(
                      "rounded-full border px-4 py-2 text-sm font-semibold",
                      s.optCores === n
                        ? "border-terracota bg-terracota text-white"
                        : "border-line bg-white",
                    )}
                  >
                    {n}
                  </button>
                ))}
                <button
                  onClick={() => reaplicar({ cores: null })}
                  className={cn(
                    "rounded-full border px-4 py-2 text-sm font-semibold",
                    s.optCores == null
                      ? "border-terracota bg-terracota text-white"
                      : "border-line bg-white",
                  )}
                >
                  Automático
                </button>
              </div>
            </div>
          ) : null}

          <div className="space-y-2">
            <p className="text-sm font-semibold">Simplificacao</p>
            <div className="flex flex-wrap gap-2">
              {(["auto", "leve", "recomendada", "forte"] as const).map((niv) => (
                <button
                  key={niv}
                  onClick={() => reaplicar({ simplificacao: niv })}
                  className={cn(
                    "rounded-full border px-3 py-2 text-sm font-semibold",
                    s.optSimplificacao === niv
                      ? "border-terracota bg-terracota text-white"
                      : "border-line bg-white",
                  )}
                >
                  {NIVEL_DETALHE[niv] ?? niv}
                </button>
              ))}
            </div>
          </div>

          <Button size="md" onClick={() => setAjustando(false)}>
            Pronto
          </Button>
        </div>
      )}
    </div>
  );
}
