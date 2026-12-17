/**
 * Observabilidade para SUPORTE (spec 19). Helper único, server-side, ADMIN ONLY.
 * Não é UI. Retorna o estado completo de uma transação sem dados sensíveis.
 */
import { createClient } from "@/lib/supabase/server";
import { getAdminClient } from "./admin-client";
import { maskEmail } from "./access-session";
import { isMatrizarProduct, planForOffer } from "./wiven-plan-map";

export interface CommerceDiagnostic {
  transactionId: string;
  purchase: Record<string, unknown> | null;
  webhookEvents: Array<Record<string, unknown>>;
  webhookProcessingStatus: string | null;
  userProvisionStatus: {
    userId: string | null;
    hasProfile: boolean;
    hasPassword: boolean | null;
  };
  entitlement: Record<string, unknown> | null;
  subscription: Record<string, unknown> | null;
  auditTimeline: Array<{ at: string; event: string; error_code: string | null }>;
  lastErrorCode: string | null;
}

/**
 * Resumo achatado e SEM PII para acompanhar o primeiro E2E real da Wiven.
 * Mesmo gate admin do getCommerceDiagnostic. Nao devolve e-mail cru, token,
 * nem raw_reference. buyer_email so mascarado.
 */
export interface E2EDiagnostic {
  transaction_id: string;
  webhook_received: boolean;
  token_valid: boolean | null; // null = nenhum webhook processado ainda p/ esse txn
  event: string | null; // provider_event_name (ou event_type interno)
  event_type: string | null;
  webhook_processing_status: string | null;
  payment_status: string | null;
  product_match: boolean | null;
  offer_code: string | null;
  plan_key: string | null;
  buyer_email_masked: string | null;
  purchase_id: string | null;
  user_id: string | null;
  user_kind: "new_user" | "existing_user" | null;
  entitlement_status: string | null;
  access_session_created: boolean;
  last_error_code: string | null;
  audit_timeline: Array<{ at: string; event: string; error_code: string | null }>;
}

export async function getE2EDiagnostic(
  transactionId: string,
): Promise<E2EDiagnostic | { error: "forbidden" | "not_found" }> {
  if (!(await callerIsAdmin())) return { error: "forbidden" };
  const t = (transactionId ?? "").trim();
  if (!t) return { error: "not_found" };

  const admin = getAdminClient();

  const purchase = (
    await admin.from("purchases").select("*").eq("provider_transaction_id", t).maybeSingle()
  ).data;

  const webhookEvents =
    (await admin
      .from("webhook_events")
      .select("event_type, provider_event_name, processing_status, error_code, created_at")
      .eq("transaction_id", t)
      .order("created_at", { ascending: true })).data ?? [];

  const audit =
    (await admin
      .from("commerce_audit")
      .select("event, error_code, created_at, detail")
      .eq("transaction_id", t)
      .order("created_at", { ascending: true })).data ?? [];

  const userId: string | null = purchase?.user_id ?? null;

  const entitlement = userId
    ? (
        await admin
          .from("entitlements")
          .select("status, plan_key")
          .eq("user_id", userId)
          .eq("product_key", "matrizar")
          .maybeSingle()
      ).data
    : null;

  const accessSession = purchase?.id
    ? (
        await admin
          .from("purchase_access_sessions")
          .select("id, is_new_user")
          .eq("purchase_id", purchase.id as string)
          .maybeSingle()
      ).data
    : null;

  const provisionedEvent = audit.find(
    (a) => a.event === "account_provisioned" || a.event === "existing_account_linked",
  )?.event;
  const userKind: E2EDiagnostic["user_kind"] =
    accessSession != null
      ? accessSession.is_new_user
        ? "new_user"
        : "existing_user"
      : provisionedEvent === "account_provisioned"
        ? "new_user"
        : provisionedEvent === "existing_account_linked"
          ? "existing_user"
          : null;

  const offerCode = (purchase?.offer_id as string | null) ?? null;
  const planKey =
    (entitlement?.plan_key as string | null) ?? (offerCode ? planForOffer(offerCode) : null);

  const productMatch =
    purchase == null
      ? null
      : isMatrizarProduct((purchase.product_id as string | null) ?? undefined);

  const lastErrorCode =
    [...audit].reverse().find((a) => a.error_code)?.error_code ??
    [...webhookEvents].reverse().find((w) => w.error_code)?.error_code ??
    null;

  return {
    transaction_id: t,
    webhook_received: webhookEvents.length > 0,
    token_valid: webhookEvents.length > 0 ? true : null,
    event:
      (webhookEvents[0]?.provider_event_name as string | null) ??
      (webhookEvents[0]?.event_type as string | null) ??
      null,
    event_type: (webhookEvents[0]?.event_type as string | null) ?? null,
    webhook_processing_status:
      (webhookEvents.at(-1)?.processing_status as string | undefined) ?? null,
    payment_status: (purchase?.payment_status as string | null) ?? null,
    product_match: productMatch,
    offer_code: offerCode,
    plan_key: (planKey as string | null) ?? null,
    buyer_email_masked: purchase?.buyer_email_normalized
      ? maskEmail(purchase.buyer_email_normalized as string)
      : null,
    purchase_id: (purchase?.id as string | null) ?? null,
    user_id: userId,
    user_kind: userKind,
    entitlement_status: (entitlement?.status as string | null) ?? null,
    access_session_created: accessSession != null,
    last_error_code: (lastErrorCode as string | null) ?? null,
    audit_timeline: audit.map((a) => ({
      at: a.created_at as string,
      event: a.event as string,
      error_code: (a.error_code as string | null) ?? null,
    })),
  };
}

async function callerIsAdmin(): Promise<boolean> {
  try {
    const supabase = createClient();
    const {
      data: { user },
    } = await supabase.auth.getUser();
    if (!user) return false;
    const { data } = await supabase
      .from("profiles")
      .select("is_admin")
      .eq("id", user.id)
      .maybeSingle();
    return Boolean(data?.is_admin);
  } catch {
    return false;
  }
}

export async function getCommerceDiagnostic(
  transactionId: string,
): Promise<CommerceDiagnostic | { error: "forbidden" | "not_found" }> {
  if (!(await callerIsAdmin())) return { error: "forbidden" };
  const t = (transactionId ?? "").trim();
  if (!t) return { error: "not_found" };

  const admin = getAdminClient();

  const purchase = (
    await admin
      .from("purchases")
      .select("*")
      .eq("provider_transaction_id", t)
      .maybeSingle()
  ).data;

  const webhookEvents =
    (await admin.from("webhook_events").select("*").eq("transaction_id", t)).data ?? [];

  const audit =
    (await admin
      .from("commerce_audit")
      .select("event, error_code, created_at")
      .eq("transaction_id", t)
      .order("created_at", { ascending: true })).data ?? [];

  let userId: string | null = purchase?.user_id ?? null;
  let hasProfile = false;
  let hasPassword: boolean | null = null;
  if (userId) {
    hasProfile = Boolean(
      (await admin.from("profiles").select("id").eq("id", userId).maybeSingle()).data,
    );
    try {
      const u = await admin.auth.admin.getUserById(userId);
      hasPassword = Boolean(u.data.user?.last_sign_in_at);
    } catch {
      hasPassword = null;
    }
  }

  const entitlement = userId
    ? (
        await admin
          .from("entitlements")
          .select("*")
          .eq("user_id", userId)
          .eq("product_key", "matrizar")
          .maybeSingle()
      ).data
    : null;

  const subscription = purchase?.provider_subscription_id
    ? (
        await admin
          .from("subscriptions")
          .select("*")
          .eq("provider", "wiven")
          .eq("provider_subscription_id", purchase.provider_subscription_id as string)
          .maybeSingle()
      ).data
    : null;

  const lastErrorCode =
    [...audit].reverse().find((a) => a.error_code)?.error_code ??
    webhookEvents.find((w) => w.error_code)?.error_code ??
    null;

  return {
    transactionId: t,
    purchase: purchase ?? null,
    webhookEvents,
    webhookProcessingStatus:
      (webhookEvents[0]?.processing_status as string | undefined) ?? null,
    userProvisionStatus: { userId, hasProfile, hasPassword },
    entitlement: entitlement ?? null,
    subscription: subscription ?? null,
    auditTimeline: audit.map((a) => ({
      at: a.created_at as string,
      event: a.event as string,
      error_code: (a.error_code as string | null) ?? null,
    })),
    lastErrorCode: (lastErrorCode as string | null) ?? null,
  };
}
