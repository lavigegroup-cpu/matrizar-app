/**
 * Modelo normalizado de evento de comércio — INDEPENDENTE do provider.
 * O resto da aplicação nunca deve depender do JSON bruto da Wiven.
 */

export type CommerceProvider = "wiven";

/** Eventos INTERNOS. NÃO são os nomes usados pela Wiven — o adapter mapeia. */
export type InternalEventType =
  | "PAYMENT_APPROVED"
  | "PAYMENT_PENDING"
  | "PAYMENT_FAILED"
  | "REFUND_CONFIRMED"
  | "CHARGEBACK_CONFIRMED"
  | "SUBSCRIPTION_RENEWED"
  | "SUBSCRIPTION_CANCELED"
  | "SUBSCRIPTION_EXPIRED"
  | "UNKNOWN";

export type InternalPaymentStatus =
  | "approved"
  | "pending"
  | "failed"
  | "refunded"
  | "chargeback"
  | "unknown";

export interface NormalizedCommerceEvent {
  provider: CommerceProvider;
  /** id do evento no provider; se não houver, o adapter calcula um hash determinístico. */
  providerEventId: string;
  /** nome cru do evento no provider (para audit/debug), quando disponível. */
  providerEventName?: string | null;
  eventType: InternalEventType;

  transactionId: string | null;
  orderId?: string | null;
  subscriptionId?: string | null;

  buyerEmail: string; // já normalizado (trim + lowercase) pelo adapter
  productId?: string | null;
  offerId?: string | null;

  amount?: number | null;
  currency?: string | null;
  paymentStatus: InternalPaymentStatus;

  occurredAt?: string | null; // ISO 8601 se o provider fornecer
  /** subconjunto ESTÁVEL do payload para audit — sem PII além do necessário. */
  rawReference?: Record<string, unknown> | null;

  // --- campos derivados pelo adapter (Wiven real) ---
  /** true se orderItems[].product.id / externalId bate com o produto Matrizar. */
  productModelOk?: boolean;
  /** ciclo da assinatura, quando presente (1 = primeira cobrança). */
  subscriptionCycle?: number | null;
  /** notas do adapter para audit (ex.: MED_ACCESS_POLICY_UNCONFIRMED). */
  notes?: string[];
}

export interface WebhookVerificationResult {
  ok: boolean;
  reason?: string;
  /** payload já desserializado (o adapter usa este objeto, não o texto cru). */
  payload?: unknown;
}

export type ProvisioningStatus = "pending" | "provisioned" | "linked" | "error";

export interface CommerceProcessResult {
  handled: boolean;
  idempotentSkip: boolean;
  eventType: InternalEventType;
  purchaseId?: string;
  userId?: string;
  isNewUser?: boolean;
  entitlementStatus?: "ACTIVE" | "INACTIVE" | "EXPIRED" | "REVOKED";
  accessSessionToken?: string; // token cru — vai no redirect/cookie, nunca no banco
  error?: string;
}

export const normalizeEmail = (raw: string): string =>
  String(raw ?? "").trim().toLowerCase();
