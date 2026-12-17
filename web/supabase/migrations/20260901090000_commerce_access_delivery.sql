-- Commerce / access delivery: COMPRA -> WEBHOOK -> CONTA -> ENTITLEMENT
--
-- Provider-agnostico. Wiven e' o unico provider suportado (`provider = 'wiven'`)
-- mas a INTERPRETACAO do payload/assinatura vive no app (WivenAdapter), nao no banco.
--
-- Toda escrita de commerce e' feita SO pelo backend com service role.
-- O usuario comum enxerga (RLS) apenas o minimo do proprio entitlement/compra.

-- ---------------------------------------------------------------- enums
do $$ begin
  create type public.internal_commerce_event as enum (
    'PAYMENT_APPROVED','PAYMENT_PENDING','PAYMENT_FAILED',
    'REFUND_CONFIRMED','CHARGEBACK_CONFIRMED',
    'SUBSCRIPTION_RENEWED','SUBSCRIPTION_CANCELED','SUBSCRIPTION_EXPIRED',
    'UNKNOWN'
  );
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.webhook_processing_status as enum (
    'received','processed','ignored','error'
  );
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.entitlement_status as enum (
    'ACTIVE','INACTIVE','EXPIRED','REVOKED'
  );
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.internal_payment_status as enum (
    'approved','pending','failed','refunded','chargeback','unknown'
  );
exception when duplicate_object then null; end $$;

-- ---------------------------------------------------------------- webhook_events (idempotencia)
create table if not exists public.webhook_events (
  id                  uuid primary key default gen_random_uuid(),
  provider            text not null,
  provider_event_id   text not null,          -- id do provider OU hash deterministico
  event_type          public.internal_commerce_event not null default 'UNKNOWN',
  provider_event_name text,                   -- nome cru do evento no provider (quando houver)
  transaction_id      text,
  payload_hash        text not null,
  processing_status   public.webhook_processing_status not null default 'received',
  processed_at        timestamptz,
  error_code          text,
  created_at          timestamptz not null default now(),
  constraint webhook_events_provider_event_uq unique (provider, provider_event_id)
);
create index if not exists webhook_events_txn_idx on public.webhook_events (transaction_id);
create index if not exists webhook_events_status_idx on public.webhook_events (processing_status);

-- ---------------------------------------------------------------- purchases
create table if not exists public.purchases (
  id                        uuid primary key default gen_random_uuid(),
  user_id                   uuid references auth.users (id) on delete set null,
  provider                  text not null,
  provider_transaction_id   text not null,
  provider_order_id         text,
  provider_subscription_id  text,
  buyer_email_normalized    text not null,
  product_id                text,
  offer_id                  text,
  amount                    numeric(12,2),
  currency                  text,
  payment_status            public.internal_payment_status not null default 'unknown',
  provider_payment_status   text,
  purchased_at              timestamptz,
  approved_at               timestamptz,
  refunded_at               timestamptz,
  chargeback_at             timestamptz,
  raw_reference             jsonb,           -- subset estavel do payload, sem PII alem do necessario
  created_at                timestamptz not null default now(),
  updated_at                timestamptz not null default now(),
  constraint purchases_provider_txn_uq unique (provider, provider_transaction_id)
);
create index if not exists purchases_user_idx on public.purchases (user_id);
create index if not exists purchases_email_idx on public.purchases (buyer_email_normalized);

-- ---------------------------------------------------------------- subscriptions (ALTER aditivo)
-- ja existe uma tabela `subscriptions` mock-era (user_id, plan_id, status, ...).
-- estende de forma aditiva p/ recorrencia de provider, sem quebrar o que existe.
alter table public.subscriptions add column if not exists provider text;
alter table public.subscriptions add column if not exists provider_subscription_id text;
alter table public.subscriptions add column if not exists product_id text;
alter table public.subscriptions add column if not exists offer_id text;
alter table public.subscriptions add column if not exists current_period_start timestamptz;
alter table public.subscriptions add column if not exists current_period_end timestamptz;
alter table public.subscriptions add column if not exists cancel_at_period_end boolean not null default false;
alter table public.subscriptions add column if not exists canceled_at timestamptz;
alter table public.subscriptions add column if not exists updated_at timestamptz not null default now();
create unique index if not exists subscriptions_provider_sub_uq
  on public.subscriptions (provider, provider_subscription_id)
  where provider_subscription_id is not null;

-- ---------------------------------------------------------------- entitlements (verdade de acesso)
create table if not exists public.entitlements (
  id                    uuid primary key default gen_random_uuid(),
  user_id               uuid not null references auth.users (id) on delete cascade,
  product_key           text not null default 'matrizar',
  plan_key              text,
  status                public.entitlement_status not null default 'INACTIVE',
  valid_from            timestamptz,
  valid_until           timestamptz,            -- null = sem expiracao (ex: vitalicio)
  source_purchase_id    uuid references public.purchases (id) on delete set null,
  source_subscription_id uuid references public.subscriptions (id) on delete set null,
  created_at            timestamptz not null default now(),
  updated_at            timestamptz not null default now(),
  constraint entitlements_user_product_uq unique (user_id, product_key)
);
create index if not exists entitlements_user_idx on public.entitlements (user_id);

-- ---------------------------------------------------------------- purchase_access_sessions (thank-you)
-- sessao curta e OPACA p/ a pagina /obrigado. Nunca expoe email/transaction na URL.
create table if not exists public.purchase_access_sessions (
  id            uuid primary key default gen_random_uuid(),
  token_hash    text not null unique,           -- sha256(token) — o token cru so vai no cookie/redirect
  purchase_id   uuid not null references public.purchases (id) on delete cascade,
  user_id       uuid references auth.users (id) on delete set null,
  is_new_user   boolean not null default true,
  provisioning_status text not null default 'pending', -- pending|provisioned|linked|error
  expires_at    timestamptz not null,
  consumed_at   timestamptz,
  created_at    timestamptz not null default now()
);
create index if not exists pas_purchase_idx on public.purchase_access_sessions (purchase_id);
create index if not exists pas_expires_idx on public.purchase_access_sessions (expires_at);

-- ---------------------------------------------------------------- commerce_audit
create table if not exists public.commerce_audit (
  id            uuid primary key default gen_random_uuid(),
  event         text not null,                  -- webhook_received | purchase_approved | account_provisioned | ...
  provider      text,
  transaction_id text,
  user_id       uuid,
  purchase_id   uuid,
  entitlement_status public.entitlement_status,
  detail        jsonb,                          -- SEM senha/token/secret
  error_code    text,
  created_at    timestamptz not null default now()
);
create index if not exists commerce_audit_txn_idx on public.commerce_audit (transaction_id);
create index if not exists commerce_audit_user_idx on public.commerce_audit (user_id);
create index if not exists commerce_audit_created_idx on public.commerce_audit (created_at desc);

-- ---------------------------------------------------------------- helper: acesso ativo
create or replace function public.has_active_entitlement(p_user uuid, p_product text default 'matrizar')
returns boolean
language sql
stable
security invoker
set search_path = public
as $$
  select exists (
    select 1 from public.entitlements e
    where e.user_id = p_user
      and e.product_key = p_product
      and e.status = 'ACTIVE'
      and (e.valid_from is null or e.valid_from <= now())
      and (e.valid_until is null or e.valid_until > now())
  );
$$;

-- ---------------------------------------------------------------- updated_at triggers
-- nome com prefixo `commerce_` p/ nao colidir com nenhuma função existente.
create or replace function public.commerce_touch_updated_at()
returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end $$;

do $$ begin
  create trigger purchases_touch before update on public.purchases
    for each row execute function public.commerce_touch_updated_at();
exception when duplicate_object then null; end $$;
do $$ begin
  create trigger entitlements_touch before update on public.entitlements
    for each row execute function public.commerce_touch_updated_at();
exception when duplicate_object then null; end $$;
do $$ begin
  create trigger subscriptions_commerce_touch before update on public.subscriptions
    for each row execute function public.commerce_touch_updated_at();
exception when duplicate_object then null; end $$;

-- ---------------------------------------------------------------- RLS
-- policies existentes (ex.: Fase 2 em `subscriptions`) sao PRESERVADAS — só
-- adicionamos as nomeadas abaixo (policies permissivas sao OR'd no Postgres).
alter table public.webhook_events            enable row level security;
alter table public.purchases                 enable row level security;
alter table public.entitlements              enable row level security;
alter table public.purchase_access_sessions  enable row level security;
alter table public.commerce_audit            enable row level security;
alter table public.subscriptions             enable row level security;

-- webhook_events: NENHUM acesso de usuario comum. Admin pode ler (observabilidade).
drop policy if exists webhook_events_admin_read on public.webhook_events;
create policy webhook_events_admin_read on public.webhook_events
  for select using (public.is_admin());

-- purchases: o dono le o MINIMO do proprio. Escrita so backend (service role ignora RLS).
drop policy if exists purchases_owner_read on public.purchases;
create policy purchases_owner_read on public.purchases
  for select using (user_id = auth.uid() or public.is_admin());

-- subscriptions: dono le o proprio.
drop policy if exists subscriptions_owner_read on public.subscriptions;
create policy subscriptions_owner_read on public.subscriptions
  for select using (user_id = auth.uid() or public.is_admin());

-- entitlements: dono le o proprio; NUNCA escreve.
drop policy if exists entitlements_owner_read on public.entitlements;
create policy entitlements_owner_read on public.entitlements
  for select using (user_id = auth.uid() or public.is_admin());

-- purchase_access_sessions: sem acesso de usuario (validacao e' server-side por token_hash).
drop policy if exists pas_admin_read on public.purchase_access_sessions;
create policy pas_admin_read on public.purchase_access_sessions
  for select using (public.is_admin());

-- commerce_audit: so admin.
drop policy if exists commerce_audit_admin_read on public.commerce_audit;
create policy commerce_audit_admin_read on public.commerce_audit
  for select using (public.is_admin());

-- (sem policies de INSERT/UPDATE/DELETE p/ role autenticada: so o service role escreve)

-- ---------------------------------------------------------------- grants
revoke all on function public.has_active_entitlement(uuid, text) from anon, public;
grant execute on function public.has_active_entitlement(uuid, text) to authenticated;
