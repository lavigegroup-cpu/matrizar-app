-- Aditiva: campos de assinatura documentados pela Wiven (subscription.*).
-- A Wiven NÃO envia currentPeriodEnd; guardamos cycle/interval/startAt e usamos
-- pagamentos confirmados (TRANSACTION_PAID) para manter o entitlement.

alter table public.subscriptions add column if not exists cycle          integer;
alter table public.subscriptions add column if not exists interval_type  text;   -- DAY | WEEK | MONTH | YEAR (Wiven)
alter table public.subscriptions add column if not exists interval_count integer;
alter table public.subscriptions add column if not exists provider_identifier text; -- subscription.identifier

comment on column public.subscriptions.cycle is
  'ciclo da assinatura (1 = primeira cobrança). Regra Matrizar: cycle > 1 = recorrência.';
