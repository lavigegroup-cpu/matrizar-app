import { ButtonLink } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { PageHeader } from "@/components/ui/PageHeader";
import { StatCard, StatGrid } from "@/components/ui/StatCard";
import { createClient } from "@/lib/supabase/server";

export default async function PlanoPage() {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  const { count } = await supabase
    .from("usage_events")
    .select("id", { count: "exact", head: true })
    .eq("operation", "gerar_matriz");

  const { data: sub } = await supabase
    .from("subscriptions")
    .select("status, plans(name)")
    .eq("user_id", user?.id ?? "")
    .maybeSingle();

  const plano = (sub?.plans as { name?: string } | null)?.name ?? "Sem plano ativo";

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <PageHeader eyebrow="Assinatura" title="Seu plano" />

      <Card>
        <CardBody className="space-y-4">
          <div>
            <p className="text-xs text-ink-muted">Plano atual</p>
            <p className="font-display text-lg font-bold text-ink">{plano}</p>
          </div>
          <StatGrid>
            <StatCard value={count ?? 0} label="Matrizes criadas" />
            <StatCard value="Ilimitadas" label="No seu plano" />
          </StatGrid>
          <ButtonLink
            href="https://example.com/#planos"
            variant="ghost"
            block={false}
          >
            Ver planos
          </ButtonLink>
        </CardBody>
      </Card>

      <p className="text-sm text-ink-muted">
        A cobrança é feita por um parceiro de pagamentos. Você pode cancelar
        quando quiser.
      </p>
    </div>
  );
}
