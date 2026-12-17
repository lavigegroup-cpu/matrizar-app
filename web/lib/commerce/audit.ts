import { getAdminClient } from "./admin-client";

export type CommerceAuditEvent =
  | "webhook_received"
  | "webhook_processed"
  | "webhook_ignored"
  | "webhook_invalid_signature"
  | "webhook_duplicate"
  | "purchase_upserted"
  | "purchase_approved"
  | "account_provisioned"
  | "existing_account_linked"
  | "entitlement_activated"
  | "entitlement_revoked"
  | "subscription_updated"
  | "provider_error";

/** Registra evento de commerce. NUNCA loga senha/token/secret/service role. */
export async function audit(input: {
  event: CommerceAuditEvent;
  provider?: string | null;
  transactionId?: string | null;
  userId?: string | null;
  purchaseId?: string | null;
  entitlementStatus?: "ACTIVE" | "INACTIVE" | "EXPIRED" | "REVOKED" | null;
  detail?: Record<string, unknown> | null;
  errorCode?: string | null;
}): Promise<void> {
  try {
    const safeDetail = sanitize(input.detail ?? null);
    await getAdminClient()
      .from("commerce_audit")
      .insert({
        event: input.event,
        provider: input.provider ?? null,
        transaction_id: input.transactionId ?? null,
        user_id: input.userId ?? null,
        purchase_id: input.purchaseId ?? null,
        entitlement_status: input.entitlementStatus ?? null,
        detail: safeDetail as never,
        error_code: input.errorCode ?? null,
      });
  } catch {
    // audit nunca deve derrubar o fluxo principal
  }
}

const REDACT = /pass(word)?|senha|secret|token|authorization|service[_-]?role|api[_-]?key/i;

function sanitize(obj: Record<string, unknown> | null): Record<string, unknown> | null {
  if (!obj) return null;
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (REDACT.test(k)) {
      out[k] = "[redacted]";
    } else if (v && typeof v === "object") {
      out[k] = "[object]";
    } else {
      out[k] = v;
    }
  }
  return out;
}
