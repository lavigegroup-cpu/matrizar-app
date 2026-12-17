"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Estilo, Formato, TipoArte } from "@/lib/types";

export const PASSOS = [
  "Arte",
  "Tecido",
  "Tamanho",
  "Maquina",
  "Estilo",
  "Revisar",
] as const;

export interface WizardDefaults {
  formato: Formato;
  modeloId: string | null;
}

export type SimplificacaoArte = "auto" | "leve" | "recomendada" | "forte";

export interface WizardState {
  passo: number;
  iniciado: boolean;

  // Passo 1 — Arte
  projectId: string | null;
  arteNomeArquivo: string | null;
  arteProcessada: boolean;
  arteResumo: unknown | null; // ResumoArte da server action
  optRemoverFundo: boolean | null;
  optCores: number | null;
  optSimplificacao: SimplificacaoArte;
  arteFundoRemovido: boolean;
  tipoArte: TipoArte | null;
  tipoArteDetectado: TipoArte | null;

  // Passo 2 — Tecido
  tecidoId: string | null;

  // Passo 3 — Tamanho
  larguraCm: number;
  alturaCm: number;
  manterProporcao: boolean;
  proporcao: number;

  // Passo 4 — Maquina
  marcaId: string | null;
  modeloId: string | null;
  escolherPeloFormato: boolean;
  formato: Formato;
  bastidorRotulo: string | null;

  // Passo 5 — Estilo
  estilo: Estilo;

  // Passo 6 — Revisar
  nomeMatriz: string;

  set: (patch: Partial<WizardState>) => void;
  iniciar: (d: WizardDefaults) => void;
  proximo: () => void;
  voltar: () => void;
  definirLargura: (v: number) => void;
  definirAltura: (v: number) => void;
  reiniciar: (d?: WizardDefaults) => void;
  /**
   * Reset TOTAL — volta a BASE e a `iniciado: false`, para o próximo acesso a
   * `/nova-matriz` recarregar os defaults reais (máquina/formato do perfil) via
   * `iniciar()`. Chamado SOMENTE depois de um sucesso confirmado (landing em
   * `/matriz/[id]?nova=1`). Nunca no envio nem em caso de erro — retry precisa
   * do estado preservado.
   */
  limpar: () => void;
}

const BASE = {
  passo: 0,
  iniciado: false,
  projectId: null as string | null,
  arteNomeArquivo: null,
  arteProcessada: false,
  arteResumo: null as unknown | null,
  optRemoverFundo: null as boolean | null,
  optCores: null as number | null,
  optSimplificacao: "auto" as SimplificacaoArte,
  arteFundoRemovido: false,
  tipoArte: null,
  tipoArteDetectado: "logo" as TipoArte,
  tecidoId: null,
  larguraCm: 10,
  alturaCm: 7.3,
  manterProporcao: true,
  proporcao: 0.73,
  marcaId: null as string | null,
  modeloId: null as string | null,
  escolherPeloFormato: false,
  formato: "PES" as Formato,
  bastidorRotulo: null as string | null,
  estilo: "automatico" as Estilo,
  nomeMatriz: "",
};

export const useWizard = create<WizardState>()(
  persist(
    (setState, getState) => ({
      ...BASE,

      set: (patch) => setState(patch),

      iniciar: (d) => {
        if (getState().iniciado) return;
        setState({ iniciado: true, formato: d.formato, modeloId: d.modeloId });
      },

      proximo: () =>
        setState({ passo: Math.min(getState().passo + 1, PASSOS.length - 1) }),
      voltar: () => setState({ passo: Math.max(getState().passo - 1, 0) }),

      definirLargura: (v) => {
        const s = getState();
        const altura = s.manterProporcao
          ? Math.round(v * s.proporcao * 10) / 10
          : s.alturaCm;
        setState({ larguraCm: v, alturaCm: altura });
      },
      definirAltura: (v) => {
        const s = getState();
        const largura = s.manterProporcao
          ? Math.round((v / s.proporcao) * 10) / 10
          : s.larguraCm;
        setState({ alturaCm: v, larguraCm: largura });
      },

      reiniciar: (d) =>
        setState({
          ...BASE,
          iniciado: true,
          formato: d?.formato ?? "PES",
          modeloId: d?.modeloId ?? null,
        }),

      limpar: () => setState({ ...BASE }),
    }),
    {
      name: "wizard-matriz-v2",
      partialize: (s) => {
        const {
          set,
          iniciar,
          proximo,
          voltar,
          definirLargura,
          definirAltura,
          reiniciar,
          limpar,
          ...rest
        } = s;
        return rest;
      },
    },
  ),
);
