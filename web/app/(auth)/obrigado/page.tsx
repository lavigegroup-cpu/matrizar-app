import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { AlertCard } from "@/components/ui/AlertCard";
import { Button, ButtonLink } from "@/components/ui/Button";
import { resolveAccessSession } from "@/lib/commerce/access-session";
import { currentUserHasAccess } from "@/lib/commerce/entitlement";
import { iniciarCriacaoSenha } from "./actions";
import { decideObrigadoView, TITULO_OBRIGADO } from "./estado";
import { ObrigadoShell } from "./ObrigadoShell";
import { RefreshButton } from "./RefreshButton";

export const dynamic = "force-dynamic";

const COOKIE = "mtz_thx";
const SUPORTE =
  "https://example.com/suporte?text=" +
  encodeURIComponent("Oi! Preciso de ajuda com o acesso à Matrizar depois da compra.");

export default async function ObrigadoPage({
  searchParams,
}: {
  searchParams: { t?: string };
}) {
  const jar = cookies();

  // Veio do checkout com ?t= (HINT) e ainda sem cookie -> delega a escrita do
  // cookie ao Route Handler (cookies().set() não pode rodar no render da page).
  // ?t= é OTIMIZAÇÃO, não requisito: se a Wiven mandar o transaction id um dia,
  // esse atalho cria a sessão direto. Sem ?t= o fluxo abaixo ainda funciona.
  if (searchParams.t && !jar.get(COOKIE)) {
    redirect(`/obrigado/consume?t=${encodeURIComponent(searchParams.t)}`);
  }

  const token = jar.get(COOKIE)?.value ?? null;
  const sess = await resolveAccessSession(token);

  // Fallback READ-ONLY: sem cookie de checkout, mas com sessão Supabase
  // autenticada + entitlement ACTIVE -> reconhece o acesso mesmo assim.
  // Nunca autoriza por e-mail/querystring; só lê o que o próprio login já prova.
  let loggedInActive = false;
  if (!sess?.entitlementActive) {
    const acc = await currentUserHasAccess();
    loggedInActive = acc.authenticated && acc.hasEntitlement;
  }

  const view = decideObrigadoView({ sess, loggedInActive });
  const emailMasked = sess?.buyerEmailMasked ?? null;

  // ---- acesso LIBERADO + primeiro acesso (conta nova, sem senha) ----------
  if (view === "liberado_novo") {
    return (
      <Shell
        title="Seu acesso está liberado!"
        subtitle="Falta só criar a sua senha para entrar."
      >
        <AlertCard title="E-mail de acesso" tone="ok">
          <strong>{emailMasked}</strong> — o mesmo e-mail utilizado na compra.
        </AlertCard>
        <form action={iniciarCriacaoSenha} className="mt-5">
          <Button type="submit">Criar minha senha e entrar</Button>
        </form>
        <div className="mt-3">
          <ButtonLink href="/entrar" variant="ghost">
            Já criou sua senha? Entrar na Matrizar
          </ButtonLink>
        </div>
        <Suporte />
        <ComprouComOutroEmail />
      </Shell>
    );
  }

  // ---- acesso LIBERADO + conta já usável (existente ou já logada) ---------
  if (view === "liberado_entrar") {
    return (
      <Shell
        title="Seu acesso está liberado!"
        subtitle="Entre com a sua conta para começar."
      >
        <p className="text-sm text-ink-muted">
          Use o mesmo e-mail utilizado na compra
          {emailMasked ? (
            <>
              {" "}
              (<strong className="text-ink">{emailMasked}</strong>)
            </>
          ) : null}
          .
        </p>
        <div className="mt-5 space-y-3">
          <ButtonLink href="/entrar">Entrar na Matrizar</ButtonLink>
          <ButtonLink href="/entrar?reset=1" variant="ghost" hard>
            Esqueci minha senha
          </ButtonLink>
        </div>
        <Suporte />
      </Shell>
    );
  }

  // ---- sessão de checkout identificável, entitlement ainda não ACTIVE -----
  // Único lugar em que "Verificar acesso" faz sentido: um refresh pode mudar
  // o estado quando o provisionamento terminar.
  if (view === "provisionando") {
    return (
      <Shell
        title="Estamos liberando seu acesso"
        subtitle="O pagamento foi confirmado. Isso costuma levar alguns segundos."
      >
        <p className="text-sm text-ink-muted">
          {emailMasked ? (
            <>
              Estamos preparando o acesso para{" "}
              <strong className="text-ink">{emailMasked}</strong>. Use o mesmo e-mail
              utilizado na compra.
            </>
          ) : (
            <>Use o mesmo e-mail utilizado na compra.</>
          )}
        </p>
        <div className="mt-5 space-y-3">
          <RefreshButton label="Verificar acesso" />
          <ButtonLink href="/entrar" variant="ghost">
            Já criei minha senha? Entrar na Matrizar
          </ButtonLink>
        </div>
        <Suporte />
      </Shell>
    );
  }

  // ---- sem sessão identificável: primeiro acesso pelo e-mail da compra ----
  // Sem contexto de compra (qualquer visitante pode abrir /obrigado direto):
  // NÃO afirmamos "Pagamento confirmado!" nem que estamos "esperando o
  // entitlement", e NÃO mostramos "Verificar acesso" (nada que um refresh possa
  // mudar). A posse do e-mail é provada pelo link seguro do Supabase Auth.
  return (
    <Shell
      title={TITULO_OBRIGADO.primeiro_acesso}
      subtitle="Vamos enviar um link seguro para o seu e-mail."
    >
      <p className="text-sm text-ink-muted">
        Se você acabou de comprar a Matrizar, use abaixo o mesmo e-mail informado no
        pagamento para criar sua senha.
      </p>
      <div className="mt-5 space-y-3">
        <ButtonLink href="/entrar?primeiro_acesso=1" hard>
          Criar minha senha de acesso
        </ButtonLink>
        <ButtonLink href="/entrar" variant="ghost">
          Já criei minha senha? Entrar na Matrizar
        </ButtonLink>
      </div>
      <Suporte />
      <ComprouComOutroEmail />
    </Shell>
  );
}

function Shell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <ObrigadoShell title={title} subtitle={subtitle}>
      {children}
    </ObrigadoShell>
  );
}

function Suporte() {
  return (
    <p className="mt-6 text-center text-sm text-ink-muted">
      Problemas com o acesso?{" "}
      <a href={SUPORTE} className="font-semibold text-red" target="_blank" rel="noreferrer">
        Falar com o suporte
      </a>
    </p>
  );
}

function ComprouComOutroEmail() {
  return (
    <p className="mt-2 text-center text-xs text-ink-muted">
      Comprou com outro e-mail por engano?{" "}
      <a href={SUPORTE} className="underline" target="_blank" rel="noreferrer">
        Fale com o suporte antes de criar uma nova conta.
      </a>
    </p>
  );
}
