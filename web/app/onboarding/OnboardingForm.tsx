"use client";

import { useMemo, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Field, Select } from "@/components/ui/Field";
import { WizardOption } from "@/components/ui/WizardOption";
import { AssetPlaceholder } from "@/components/ui/AssetPlaceholder";
import { BrandMark } from "@/components/ui/BrandMark";
import { IconArrowLeft } from "@/components/ui/Icon";
import { formatosDisponiveis } from "@/lib/ui-constants";
import type { Catalogo } from "@/lib/types";
import { salvarMaquina } from "./actions";

const SLIDES = [
  {
    asset: "Ilustração: arte → pontos",
    step: "arte" as const,
    titulo: "Da sua arte à matriz.",
    texto: "Sem precisar aprender um programa complicado.",
    cta: "Começar",
  },
  {
    asset: "Foto: toalha + malha + algodão",
    step: "tecido" as const,
    titulo: "O tecido também importa.",
    texto:
      "A Matrizar prepara os pontos pensando em onde você vai bordar.",
    cta: "Continuar",
  },
  {
    asset: "Ilustração: máquina + PES / DST / JEF",
    step: "maquina" as const,
    titulo: "Preparada para a sua máquina.",
    texto: "Escolha a sua máquina uma vez. Nas próximas, é um toque.",
    cta: "Configurar minha máquina",
  },
];

export function OnboardingForm({
  catalogo,
  nome,
}: {
  catalogo: Catalogo;
  nome: string;
}) {
  const [tela, setTela] = useState(0);
  const [marcaId, setMarcaId] = useState("");
  const [modeloId, setModeloId] = useState("");
  const [semModelo, setSemModelo] = useState(false);
  const [formato, setFormato] = useState("");
  const [enviando, setEnviando] = useState(false);

  const modelosDaMarca = useMemo(
    () => catalogo.modelos.filter((m) => m.marcaId === marcaId),
    [catalogo.modelos, marcaId],
  );
  const podeSalvar = semModelo ? !!formato : !!modeloId;

  async function enviar() {
    setEnviando(true);
    const fd = new FormData();
    fd.set("marcaId", marcaId);
    fd.set("modeloId", semModelo ? "" : modeloId);
    fd.set("formato", semModelo ? formato : "");
    await salvarMaquina(fd);
  }

  const progresso =
    tela < 3 ? ["•", "•", "•"].map((_, i) => i <= tela) : [true, true, true];

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="container-app flex items-center justify-between py-5">
        <BrandMark />
        {tela > 0 ? (
          <button
            onClick={() => setTela((t) => t - 1)}
            className="inline-flex items-center gap-1 text-sm font-semibold text-ink-muted"
          >
            <IconArrowLeft className="h-4 w-4" /> Voltar
          </button>
        ) : (
          <button
            onClick={() => setTela(3)}
            className="text-sm font-semibold text-ink-muted"
          >
            Pular
          </button>
        )}
      </header>

      <main className="container-app flex flex-1 flex-col justify-center py-8">
        <div className="mx-auto w-full max-w-md">
          {tela < 3 ? (
            <div className="space-y-6 text-center">
              <div className="mx-auto max-w-xs">
                <AssetPlaceholder
                  label={SLIDES[tela].asset}
                  step={SLIDES[tela].step}
                  ratio="4/3"
                />
              </div>
              <div className="space-y-2">
                <h1 className="text-[clamp(1.6rem,6vw,2.1rem)] font-extrabold">
                  {SLIDES[tela].titulo}
                </h1>
                <p className="text-ink-muted">{SLIDES[tela].texto}</p>
              </div>
              <div className="flex justify-center gap-1.5">
                {progresso.map((on, i) => (
                  <span
                    key={i}
                    className={
                      "h-1.5 rounded-pill transition-all " +
                      (on ? "w-6 bg-red" : "w-1.5 bg-line")
                    }
                  />
                ))}
              </div>
              <Button onClick={() => setTela(tela + 1)} block={false}>
                {SLIDES[tela].cta}
              </Button>
            </div>
          ) : tela === 3 ? (
            <div className="space-y-5">
              <div className="space-y-1 text-center">
                <h1 className="text-2xl font-extrabold">
                  Qual máquina você usa?
                </h1>
                <p className="text-ink-muted">
                  {nome ? `${nome}, ` : ""}isso deixa as suas matrizes prontas
                  para a sua máquina.
                </p>
              </div>

              <Field label="Marca" htmlFor="marca">
                <Select
                  id="marca"
                  value={marcaId}
                  onChange={(e) => {
                    setMarcaId(e.target.value);
                    setModeloId("");
                    setSemModelo(false);
                  }}
                >
                  <option value="">Selecione a marca</option>
                  {catalogo.marcas.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.nome}
                    </option>
                  ))}
                </Select>
              </Field>

              {marcaId && !semModelo ? (
                <Field label="Modelo" htmlFor="modelo">
                  <Select
                    id="modelo"
                    value={modeloId}
                    onChange={(e) => setModeloId(e.target.value)}
                  >
                    <option value="">Selecione o modelo</option>
                    {modelosDaMarca.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.nome}
                      </option>
                    ))}
                  </Select>
                </Field>
              ) : null}

              {marcaId && !semModelo ? (
                <button
                  className="text-sm font-semibold text-red"
                  onClick={() => setSemModelo(true)}
                >
                  Não encontrou a sua máquina? Escolher pelo formato
                </button>
              ) : null}

              {semModelo ? (
                <Field
                  label="Qual formato a sua máquina aceita?"
                  hint="Se não souber, consulte o manual da máquina."
                >
                  <div className="space-y-2">
                    {formatosDisponiveis.slice(0, 3).map((f) => (
                      <WizardOption
                        key={f.id}
                        title={f.id}
                        description={f.rotulo}
                        selected={formato === f.id}
                        onSelect={() => setFormato(f.id)}
                      />
                    ))}
                  </div>
                </Field>
              ) : null}

              <Button
                onClick={() => setTela(4)}
                disabled={!podeSalvar}
              >
                Continuar
              </Button>
            </div>
          ) : (
            <div className="space-y-6 text-center">
              <div className="mx-auto max-w-[10rem]">
                <AssetPlaceholder
                  label="Ilustração: tudo pronto"
                  step="previa"
                  ratio="1/1"
                />
              </div>
              <div className="space-y-2">
                <h1 className="text-2xl font-extrabold">Tudo pronto!</h1>
                <p className="text-ink-muted">
                  A sua máquina fica salva como padrão. Vamos criar a sua
                  primeira matriz.
                </p>
              </div>
              <Button onClick={enviar} disabled={enviando} block={false}>
                {enviando ? "Salvando…" : "Criar minha primeira matriz"}
              </Button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
