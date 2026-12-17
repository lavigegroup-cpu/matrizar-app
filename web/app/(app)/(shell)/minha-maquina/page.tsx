import { ButtonLink } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { PageHeader } from "@/components/ui/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { AssetPlaceholder } from "@/components/ui/AssetPlaceholder";
import { Pill } from "@/components/ui/Pill";
import { IconMachine } from "@/components/ui/Icon";
import { getPerfil } from "@/lib/data";

export default async function MinhaMaquinaPage() {
  const perfil = await getPerfil();
  const maquina = perfil?.maquinaPadrao ?? null;
  const nome =
    maquina && [maquina.marca, maquina.modelo].filter(Boolean).join(" ");

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Configuração" title="Minha máquina" />

      {maquina ? (
        <Card>
          <CardBody className="space-y-5">
            <div className="flex items-start gap-4">
              <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-field bg-step-maquina-tint text-step-maquina-text">
                <IconMachine className="h-7 w-7" />
              </span>
              <div>
                <p className="text-xs text-ink-muted">Sua máquina</p>
                <p className="font-display text-lg font-bold text-ink">
                  {nome || "Escolhida pelo formato"}
                </p>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <p className="text-xs text-ink-muted">Formato do arquivo</p>
                <p className="mt-1">
                  <span className="rounded-tag bg-ink px-2.5 py-1 font-display text-xs font-bold tracking-wide text-white">
                    {maquina.formato}
                  </span>
                </p>
              </div>
              {maquina.bastidores.length > 0 ? (
                <div>
                  <p className="text-xs text-ink-muted">Bastidores</p>
                  <div className="mt-1 flex flex-wrap gap-2">
                    {maquina.bastidores.map((b) => (
                      <Pill key={b.rotulo} className="px-3 py-1 text-xs">
                        {b.rotulo}
                      </Pill>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>

            <ButtonLink href="/onboarding" variant="ghost" block={false}>
              Trocar máquina
            </ButtonLink>
          </CardBody>
        </Card>
      ) : (
        <EmptyState
          title="Você ainda não configurou a sua máquina"
          description="Assim as suas matrizes já saem no formato certo para bordar."
          illustration={
            <AssetPlaceholder
              label="Máquina de bordar"
              step="maquina"
              ratio="4/3"
            />
          }
          action={
            <ButtonLink href="/onboarding" size="lg" block={false}>
              Configurar máquina
            </ButtonLink>
          }
        />
      )}

      <p className="text-sm text-ink-muted">
        Por enquanto uma máquina principal já é suficiente.
      </p>
    </div>
  );
}
