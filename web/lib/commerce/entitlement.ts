import { getAdminClient } from "./admin-client";
import { createClient } from "@/lib/supabase/server";

export type EntitlementStatus = "ACTIVE" | "INACTIVE" | "EXPIRED" | "REVOKED";
export const PRODUCT_KEY = "matrizar";

export interface EntitlementInput {
  userId: string;
  planKey?: string | null;
  validFrom?: string | null;
  validUntil?: string | null; // null = sem expiração (ex.: vitalício)
  sourcePurchaseId?: string | null;
  sourceSubscriptionId?: string | null;
}

/** upsert (user_id, product_key) -> ACTIVE. */
export async function activateEntitlement(input: EntitlementInput): Promise<void> {
  const admin = getAdminClient();
  await admin.from("entitlements").upsert(
    {
      user_id: input.userId,
      product_key: PRODUCT_KEY,
      plan_key: input.planKey ?? null,
      status: "ACTIVE",
      valid_from: input.validFrom ?? new Date().toISOString(),
      valid_until: input.validUntil ?? null,
      source_purchase_id: input.sourcePurchaseId ?? null,
      source_subscription_id: input.sourceSubscriptionId ?? null,
    },
    { onConflict: "user_id,product_key" },
  );
}

/**
 * Revoga acesso SE a compra informada for a fonte vigente do entitlement.
 * (refund/chargeback de uma compra antiga não derruba acesso de uma nova.)
 */
export async function revokeEntitlementIfSource(
  userId: string,
  purchaseId: string,
  reason: "refund" | "chargeback",
): Promise<boolean> {
  const admin = getAdminClient();
  const cur = await admin
    .from("entitlements")
    .select("id, source_purchase_id, status")
    .eq("user_id", userId)
    .eq("product_key", PRODUCT_KEY)
    .maybeSingle();

  if (!cur.data) return false;
  if (cur.data.source_purchase_id !== purchaseId) return false;

  await admin
    .from("entitlements")
    .update({ status: "REVOKED", valid_until: new Date().toISOString() })
    .eq("id", cur.data.id);
  void reason;
  return true;
}

export async function setEntitlementPeriod(
  userId: string,
  validUntil: string | null,
): Promise<void> {
  const admin = getAdminClient();
  await admin
    .from("entitlements")
    .update({ status: "ACTIVE", valid_until: validUntil })
    .eq("user_id", userId)
    .eq("product_key", PRODUCT_KEY);
}

/** Verdade de acesso para as rotas pagas (sessão autenticada + entitlement válido). */
export async function currentUserHasAccess(): Promise<{
  authenticated: boolean;
  hasEntitlement: boolean;
  userId: string | null;
}> {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) return { authenticated: false, hasEntitlement: false, userId: null };

  const { data } = await supabase.rpc("has_active_entitlement", {
    p_user: user.id,
    p_product: PRODUCT_KEY,
  });
  return { authenticated: true, hasEntitlement: Boolean(data), userId: user.id };
}
