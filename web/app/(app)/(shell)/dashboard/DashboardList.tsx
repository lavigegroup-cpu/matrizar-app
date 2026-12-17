"use client";

import { ButtonLink } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { AssetPlaceholder } from "@/components/ui/AssetPlaceholder";
import { SectionHeader } from "@/components/ui/PageHeader";
import { ProjectCard } from "@/components/ProjectCard";
import {
  IconArt,
  IconFolder,
  IconMachine,
  IconWhatsApp,
  IconPlus,
} from "@/components/ui/Icon";
import type { Matriz } from "@/lib/types";

function saudacao() {
  const h = new Date().getHours();
  if (h < 12) return "Bom dia";
  if (h < 18) return "Boa tarde";
  return "Boa noite";
}

const SHORTCUTS = [
  { href: "/nova-matriz", label: "Nova matriz", Icon: IconArt, tint: "bg-step-arte-tint text-step-arte-text" },
  { href: "/projetos", label: "Meus projetos", Icon: IconFolder, tint: "bg-step-tecido-tint text-step-tecido-text" },
  { href: "/minha-maquina", label: "Minha máquina", Icon: IconMachine, tint: "bg-step-maquina-tint text-step-maquina-text" },
  { href: "/ajuda", label: "Ajuda", Icon: IconWhatsApp, tint: "bg-step-tamanho-tint text-step-tamanho-text" },
];

export function DashboardList({
  nome,
  matrizes,
}: {
  nome: string;
  matrizes: Matriz[];
}) {
  const primeiroNome = nome.trim().split(/\s+/)[0] || "por aí";
  const recentes = [...matrizes]
    .sort((a, b) => +new Date(b.criadaEm) - +new Date(a.criadaEm))
    .slice(0, 4);

  return (
    <div className="space-y-8">
      <header className="space-y-1">
        <p className="eyebrow">Seu ateliê</p>
        <h1 className="text-[clamp(1.6rem,6vw,2.1rem)] font-extrabold">
          {saudacao()}, {primeiroNome} 👋
        </h1>
        <p className="text-ink-muted">Qual arte vamos transformar hoje?</p>
      </header>

      {/* Hero card */}
      <Card className="relative overflow-hidden !border-transparent bg-ink text-white shadow-feature">
        <span className="brand-bloom" style={{ background: "radial-gradient(closest-side, rgba(255,106,95,.22), transparent 70%)" }} />
        <div className="relative flex flex-col gap-4 p-6 sm:p-8">
          <div className="max-w-lg space-y-2">
            <h2 className="text-[clamp(1.35rem,4.5vw,1.7rem)] font-extrabold text-white">
              Tem uma arte para bordar?
            </h2>
            <p className="text-[15px] text-white/70">
              Envie, escolha o tecido e baixe a matriz pronta para a sua máquina.
            </p>
            <div className="pt-1">
              <ButtonLink href="/nova-matriz" size="lg" block={false}>
                <IconPlus /> Criar nova matriz
              </ButtonLink>
            </div>
          </div>
        </div>
      </Card>

      {/* Shortcuts */}
      <div className="grid grid-cols-2 gap-3">
        {SHORTCUTS.map(({ href, label, Icon, tint }) => (
          <a
            key={href}
            href={href}
            className="flex items-center gap-3 rounded-card border border-line bg-card p-4 shadow-card transition-shadow hover:shadow-feature"
          >
            <span className={`flex h-11 w-11 items-center justify-center rounded-field ${tint}`}>
              <Icon className="h-5 w-5" />
            </span>
            <span className="font-display text-[15px] font-bold text-ink">
              {label}
            </span>
          </a>
        ))}
      </div>

      {/* Projetos recentes */}
      <section className="space-y-3">
        <SectionHeader
          title="Projetos recentes"
          href={matrizes.length ? "/projetos" : undefined}
        />

        {matrizes.length === 0 ? (
          <EmptyState
            title="Nenhuma matriz ainda"
            description="Sua primeira matriz começa com uma imagem: um nome, um monograma ou um logo."
            illustration={
              <AssetPlaceholder
                label="Bastidor vazio + linha"
                step="previa"
                ratio="4/3"
              />
            }
            action={
              <ButtonLink href="/nova-matriz" size="lg" block={false}>
                <IconPlus /> Criar minha primeira matriz
              </ButtonLink>
            }
          />
        ) : (
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {recentes.map((m) => (
              <ProjectCard key={m.id} m={m} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
