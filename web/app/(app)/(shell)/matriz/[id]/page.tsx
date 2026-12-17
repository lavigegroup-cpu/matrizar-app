import { notFound } from "next/navigation";
import { ButtonLink } from "@/components/ui/Button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { Card, CardBody } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/Badge";
import { Pill } from "@/components/ui/Pill";
import { MediaFrame, FloatPill } from "@/components/ui/MediaFrame";
import { StatCard, StatGrid } from "@/components/ui/StatCard";
import { AlertCard } from "@/components/ui/AlertCard";
import { AssetPlaceholder } from "@/components/ui/AssetPlaceholder";
import { IconArrowLeft, IconDownload } from "@/components/ui/Icon";
import { AntesDepois } from "@/components/preview/AntesDepois";
import { getCatalogo } from "@/lib/catalog";
import {
  getArtePreview,
  getMatriz,
  getPatternResumo,
  getRecomendacoes,
} from "@/lib/data";
import { dimensoes } from "@/lib/format";
import type { StatusUI } from "@/lib/design-tokens";
import { MatrizAcoes } from "./MatrizAcoes";
import { SimulacaoPlayer } from "./SimulacaoPlayer";
import { MachineFileDownload } from "./MachineFileDownload";
import { MatrizDebug } from "./MatrizDebug";
import { LimparWizard } from "./LimparWizard";

export default async function MatrizPage({
  params,
  searchParams,
}: {
  params: { id: string };
  searchParams: { debug?: string; nova?: string; erro?: string };
}) {
  const matriz = await getMatriz(params.id);
  if (!matriz) notFound();

  const debug = searchParams?.debug === "1";
  const avisoNova = searchParams?.nova === "1";
  const avisoErro = searchParams?.erro === "1";
  const [catalogo, , arte, pattern] = await Promise.all([
    getCatalogo(),
    getRecomendacoes(matriz.tecidoId, matriz.estilo),
    getArtePreview(matriz.id),
    getPatternResumo(matriz.id),
  ]);
  const tecido = catalogo.tecidos.find((t) => t.id === matriz.tecidoId);
  const rascunho = matriz.status === "rascunho";
  const pronto = pattern?.status === "pronto";
  const podeBaixar =
    process.env.ENABLE_MACHINE_FILE_DOWNLOAD === "true" &&
    !!pattern?.readyForExport &&
    !!pattern?.sequenceOk &&
    !!pattern?.simulationOk &&
    ["DST", "PES", "JEF"].includes(matriz.formato);
  const precisaAjuste =
    pronto && !pattern?.readyForExport && (pattern?.pendingObjectCount ?? 0) > 0;

  const statusUi: StatusUI = rascunho
    ? "rascunho"
    : pattern?.status === "erro" || matriz.status === "erro"
      ? "ajuste"
      : precisaAjuste
        ? "ajuste"
        : pronto && pattern?.readyForMachineExport
          ? "pronta"
          : pronto
            ? "previa"
            : "processando";

  const chips = [tecido?.nome, dimensoes(matriz.largura, matriz.altura), matriz.formato]
    .filter(Boolean)
    .map((c, i) => (
      <Pill key={i} className="px-3 py-1 text-xs">
        {c}
      </Pill>
    ));

  return (
    <div className="space-y-6">
      <ButtonLink
        href="/projetos"
        variant="ghost"
        size="sm"
        block={false}
        className="!border-transparent !px-0 !text-ink-muted"
      >
        <IconArrowLeft className="h-4 w-4" /> Projetos
      </ButtonLink>

      {avisoNova ? (
        <>
          <LimparWizard />
          <StatusBanner tone="ok" title="Matriz criada ✅">
            Sua matriz foi preparada. Confira a prévia e os dados antes de baixar.
          </StatusBanner>
        </>
      ) : null}
      {avisoErro ? (
        <StatusBanner
          tone="error"
          title="Não conseguimos concluir a ação desta vez."
          actions={
            <>
              <ButtonLink href={`/matriz/${matriz.id}`} size="sm" block={false}>
                Tentar novamente
              </ButtonLink>
              <ButtonLink href="/nova-matriz" variant="secondary" size="sm" block={false}>
                Trocar arte
              </ButtonLink>
            </>
          }
        >
          Você pode tentar novamente ou voltar e trocar a arte.
        </StatusBanner>
      ) : null}

      <header className="space-y-2">
        <StatusBadge status={statusUi} />
        <h1 className="text-[clamp(1.55rem,6vw,2rem)] font-extrabold">
          {matriz.nome}
        </h1>
        <div className="flex flex-wrap gap-2">{chips}</div>
      </header>

      {rascunho ? (
        <Card>
          <CardBody className="space-y-3">
            <p className="text-ink-muted">
              {arte?.processedUrl
                ? "Sua arte está pronta. Continue para escolher tecido, tamanho e máquina."
                : "Esta matriz ainda é um rascunho."}
            </p>
            <ButtonLink href="/nova-matriz">Continuar</ButtonLink>
          </CardBody>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr] lg:items-start">
          {/* coluna do preview */}
          <div className="space-y-5">
            {pattern?.finalPreviewUrl ? (
              <MediaFrame
                padded
                float={
                  <>
                    <FloatPill pos="tl">{matriz.formato}</FloatPill>
                    {tecido?.nome ? (
                      <FloatPill pos="tr">{tecido.nome}</FloatPill>
                    ) : null}
                    <FloatPill pos="bl">
                      {dimensoes(matriz.largura, matriz.altura)}
                    </FloatPill>
                    {pattern.paletteHex?.length ? (
                      <FloatPill pos="br">
                        {pattern.paletteHex.length}{" "}
                        {pattern.paletteHex.length === 1 ? "cor" : "cores"}
                      </FloatPill>
                    ) : null}
                  </>
                }
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={pattern.finalPreviewUrl}
                  alt="Prévia da matriz bordada"
                  className="mx-auto w-full"
                />
              </MediaFrame>
            ) : (
              <AssetPlaceholder
                label={
                  pronto ? "Prévia em construção" : "Preparando a sua prévia…"
                }
                step="previa"
                ratio="5/4"
              />
            )}

            {pattern?.simulationTimelineUrl ? (
              <SimulacaoPlayer
                timelineUrl={pattern.simulationTimelineUrl}
                widthMm={matriz.largura}
                heightMm={matriz.altura}
                paletteHex={pattern.paletteHex}
              />
            ) : null}

            {arte?.processedUrl ? (
              <section className="space-y-2">
                <h2 className="text-base font-bold">Sua arte</h2>
                <AntesDepois
                  originalUrl={arte.originalUrl}
                  processedUrl={arte.processedUrl}
                />
              </section>
            ) : null}
          </div>

          {/* coluna dos dados */}
          <div className="space-y-5">
            {pronto ? (
              <StatGrid>
                <StatCard
                  value={pattern!.simulationStitchCount.toLocaleString("pt-BR")}
                  label="Pontos"
                />
                <StatCard
                  value={pattern!.paletteHex?.length || matriz.qtdCores || "—"}
                  label="Cores"
                />
                <StatCard
                  value={dimensoes(matriz.largura, matriz.altura).replace(
                    " cm",
                    "",
                  )}
                  label="Tamanho (cm)"
                />
                <StatCard
                  value={
                    pattern!.estimatedMachineTimeSeconds > 0
                      ? `~${Math.max(1, Math.round(pattern!.estimatedMachineTimeSeconds / 60))} min`
                      : "—"
                  }
                  label="Tempo estimado"
                />
              </StatGrid>
            ) : null}

            {tecido?.nome ? (
              <Card>
                <CardBody className="flex items-center gap-4">
                  <div className="h-14 w-14 shrink-0 overflow-hidden rounded-field">
                    <AssetPlaceholder
                      label=""
                      step="tecido"
                      ratio="1/1"
                      className="!p-0"
                    />
                  </div>
                  <div>
                    <p className="text-xs text-ink-muted">Preparada para</p>
                    <p className="font-display font-bold text-ink">
                      {tecido.nome}
                    </p>
                  </div>
                </CardBody>
              </Card>
            ) : null}

            <Card>
              <CardBody className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs text-ink-muted">Sua máquina usa</p>
                  <p className="font-display font-bold text-ink">
                    {matriz.formato}
                  </p>
                </div>
                <span className="rounded-tag bg-ink px-3 py-1.5 font-display text-xs font-bold tracking-wide text-white">
                  {matriz.formato}
                </span>
              </CardBody>
            </Card>

            {pattern?.hoopFits === false ? (
              <AlertCard title="Não cabe no bastidor escolhido">
                Neste tamanho o bordado não cabe. Use um bastidor maior ou reduza
                o tamanho da matriz.
              </AlertCard>
            ) : null}

            {precisaAjuste ? (
              <AlertCard
                title="Uma parte da sua arte precisa de ajuste"
                actions={
                  <>
                    <ButtonLink
                      href="/nova-matriz"
                      variant="primary"
                      size="sm"
                      block={false}
                    >
                      Tentar outra arte
                    </ButtonLink>
                  </>
                }
              >
                Nem tudo pôde ser preparado automaticamente. Você pode tentar uma
                arte com traços mais simples.
              </AlertCard>
            ) : podeBaixar ? (
              <MachineFileDownload
                projectId={matriz.id}
                formato={matriz.formato}
              />
            ) : pronto ? (
              <Card>
                <CardBody className="space-y-1">
                  <p className="flex items-center gap-2 font-display font-bold text-ink">
                    <IconDownload className="h-5 w-5 text-ink-muted" />
                    Arquivo em preparação
                  </p>
                  <p className="text-sm text-ink-muted">
                    A prévia está pronta. O arquivo da máquina entra na próxima
                    etapa.
                  </p>
                </CardBody>
              </Card>
            ) : null}

            <MatrizAcoes id={matriz.id} favorita={matriz.favorita} />
          </div>
        </div>
      )}

      {debug && pattern ? <MatrizDebug pattern={pattern} /> : null}
    </div>
  );
}
