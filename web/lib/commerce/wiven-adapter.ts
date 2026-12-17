/**
 * WIVEN ADAPTER — contrato REAL (documentação oficial da Wiven).
 *
 * Autenticação documentada: `payload.token` deve bater com o token gerado pela
 * Wiven ao cadastrar o webhook no painel (env `WIVEN_WEBHOOK_TOKEN`). Não há
 * HMAC/header de assinatura documentado. `x-public-key` / `x-secret-key` são para
 * chamadas Matrizar→Wiven, NÃO para validar webhook.
 */
import crypto from "node:crypto";
import type {
  InternalEventType,
  NormalizedCommerceEvent,
  WebhookVerificationResult,
} from "./types";
import { normalizeEmail } from "./types";
import { isMatrizarProduct } from "./wiven-plan-map";

export const WIVEN_TOKEN_MISSING = "WIVEN_WEBHOOK_TOKEN_MISSING" as const;
export const WIVEN_TOKEN_INVALID = "WIVEN_WEBHOOK_TOKEN_INVALID" as const;

/** DEV_ACCEPT nunca vale em produção, mesmo se alguém setar =1 por engano. */
export function devAcceptEnabled(): boolean {
  if (process.env.NODE_ENV === "production") return false;
  return process.env.WIVEN_WEBHOOK_DEV_ACCEPT === "1";
}

/** eventos técnicos documentados pela Wiven. */
export const WIVEN_EVENTS = [
  "TRANSACTION_CREATED",
  "TRANSACTION_PAID",
  "TRANSACTION_CANCELED",
  "TRANSACTION_REFUNDED",
  "TRANSACTION_CHARGED_BACK",
  "TRANSFER_CREATED",
  "TRANSFER_COMPLETED",
  "TRANSFER_FAILED",
  "SESSION_CREATED",
  "SESSION_UPDATED",
  "SESSION_ABANDONED",
  "CHARGEBACK_CREATED",
  "CHARGEBACK_UPDATED",
  "MED_CREATED",
  "MED_UPDATED",
] as const;
export type WivenEvent = (typeof WIVEN_EVENTS)[number];

/** status documentados da transação. */
export type WivenTxnStatus =
  | "COMPLETED"
  | "PENDING"
  | "FAILED"
  | "REFUNDED"
  | "CHARGED_BACK";

export interface WivenAdapter {
  /** true quando WIVEN_WEBHOOK_TOKEN está configurado (eventos documentados). */
  readonly productionReady: boolean;
  verify(input: {
    rawBody: string;
    headers: Headers;
    secret: string | undefined;
  }): Promise<WebhookVerificationResult>;
  parse(payload: unknown): NormalizedCommerceEvent;
}

// --------------------------------------------------------------- helpers de path
function pick(root: any, path: string): any {
  return path.split(".").reduce<any>((o, seg) => (o == null ? o : o[seg]), root);
}
const numOrNull = (v: unknown): number | null => {
  if (v == null || v === "") return null;
  const n = typeof v === "number" ? v : Number(String(v).replace(",", "."));
  return Number.isFinite(n) ? n : null;
};

/** compara token do payload com o esperado — timing-safe, tamanhos iguais primeiro. */
export function tokenMatches(received: unknown, expected: string | undefined): boolean {
  if (!expected) return false;
  if (typeof received !== "string" || received.length === 0) return false;
  const a = Buffer.from(received);
  const b = Buffer.from(expected);
  if (a.length !== b.length) return false;
  try {
    return crypto.timingSafeEqual(a, b);
  } catch {
    return false;
  }
}

// --------------------------------------------------------------- mapeamento
export interface WivenMapResult {
  eventType: InternalEventType;
  notes: string[];
}

/** Mapa CONSERVADOR dos eventos documentados -> enum interno. */
export function mapWivenEvent(
  event: string | null | undefined,
  txnStatus: string | null | undefined,
  chargebackType: string | null | undefined,
): WivenMapResult {
  const e = (event ?? "").toUpperCase();
  const s = (txnStatus ?? "").toUpperCase();
  const notes: string[] = [];

  switch (e) {
    case "TRANSACTION_PAID":
      if (s === "COMPLETED") return { eventType: "PAYMENT_APPROVED", notes };
      notes.push(`transaction_paid_status_${s || "unknown"}`);
      return { eventType: "UNKNOWN", notes };

    case "TRANSACTION_CREATED":
      if (s === "PENDING") return { eventType: "PAYMENT_PENDING", notes };
      if (s === "COMPLETED") {
        // NÃO substituir TRANSACTION_PAID silenciosamente no 1º release.
        notes.push("transaction_created_completed_inconsistency");
        return { eventType: "UNKNOWN", notes };
      }
      notes.push(`transaction_created_status_${s || "unknown"}`);
      return { eventType: "UNKNOWN", notes };

    case "TRANSACTION_REFUNDED":
      if (s && s !== "REFUNDED") notes.push(`refund_status_${s}`);
      return { eventType: "REFUND_CONFIRMED", notes };

    case "TRANSACTION_CHARGED_BACK":
      if (s && s !== "CHARGED_BACK") notes.push(`chargeback_txn_status_${s}`);
      return { eventType: "CHARGEBACK_CONFIRMED", notes };

    case "TRANSACTION_CANCELED":
      // doc: pode vir com status PENDING. NÃO é PAYMENT_FAILED. NÃO libera.
      notes.push("transaction_canceled");
      return { eventType: "UNKNOWN", notes };

    case "CHARGEBACK_CREATED":
    case "CHARGEBACK_UPDATED":
      // disputa a nível de chargeback (type CHARGEBACK). NÃO revoga aqui —
      // TRANSACTION_CHARGED_BACK é a confirmação documentada da perda.
      notes.push(`chargeback_dispute_${e === "CHARGEBACK_CREATED" ? "created" : "updated"}`);
      if ((chargebackType ?? "").toUpperCase() === "MED") notes.push("MED_ACCESS_POLICY_UNCONFIRMED");
      return { eventType: "UNKNOWN", notes };

    case "MED_CREATED":
    case "MED_UPDATED":
      notes.push(`med_${e === "MED_CREATED" ? "created" : "updated"}`);
      notes.push("MED_ACCESS_POLICY_UNCONFIRMED"); // não revoga automaticamente
      return { eventType: "UNKNOWN", notes };

    case "TRANSFER_CREATED":
    case "TRANSFER_COMPLETED":
    case "TRANSFER_FAILED":
    case "SESSION_CREATED":
    case "SESSION_UPDATED":
    case "SESSION_ABANDONED":
      notes.push("no_commerce_impact");
      return { eventType: "UNKNOWN", notes };

    default:
      notes.push("unrecognized_event");
      return { eventType: "UNKNOWN", notes };
  }
}

// --------------------------------------------------------------- idempotência
export function wivenEventId(payload: any): string {
  const e = String(pick(payload, "event") ?? "");
  const h = (s: string) => crypto.createHash("sha256").update(s).digest("hex");

  if (e.startsWith("TRANSACTION_")) {
    return h(
      [
        "wiven",
        e,
        pick(payload, "transaction.id") ?? "",
        pick(payload, "subscription.cycle") ?? "",
        pick(payload, "transaction.status") ?? "",
      ].join("|"),
    );
  }
  if (e.startsWith("CHARGEBACK_") || e.startsWith("MED_")) {
    return h(
      [
        "wiven",
        e,
        pick(payload, "chargeback.id") ?? "",
        pick(payload, "chargeback.status") ?? "",
        pick(payload, "chargeback.updatedAt") ?? "",
      ].join("|"),
    );
  }
  if (e.startsWith("SESSION_")) {
    return h(
      [
        "wiven",
        e,
        pick(payload, "checkoutSessionGuid") ?? pick(payload, "session.guid") ?? "",
        pick(payload, "checkoutSessionUpdatedAt") ?? pick(payload, "session.updatedAt") ?? "",
      ].join("|"),
    );
  }
  if (e.startsWith("TRANSFER_")) {
    return h(
      [
        "wiven",
        e,
        pick(payload, "withdraw.id") ?? "",
        pick(payload, "withdraw.updatedAt") ?? "",
      ].join("|"),
    );
  }
  // fallback estável
  return h(["wiven", e, JSON.stringify(sanitizeForAudit(payload))].join("|"));
}

// --------------------------------------------------------------- PII
const PII_KEYS = new Set([
  "cpf",
  "cnpj",
  "internationalDocument", // visto no payload real da Wiven (documento = PII)
  "phone",
  "address",
  "ip",
  "userAgent",
  "user_agent",
]);

/** subset ESTÁVEL do payload SEM PII (spec 18). Só o que serve p/ diagnóstico. */
export function sanitizeForAudit(payload: any): Record<string, unknown> {
  const p = payload ?? {};
  const t = p.transaction ?? {};
  const sub = p.subscription ?? {};
  const cb = p.chargeback ?? {};
  const products = Array.isArray(p.orderItems)
    ? p.orderItems.map((oi: any) => ({
        productId: oi?.product?.id ?? null,
        externalId: oi?.product?.externalId ?? null,
      }))
    : [];
  return {
    event: p.event ?? null,
    offerCode: p.offerCode ?? null,
    products,
    "client.email": p.client?.email ? normalizeEmail(String(p.client.email)) : null,
    "transaction.id": t.id ?? null,
    "transaction.status": t.status ?? null,
    "transaction.amount": numOrNull(t.amount),
    "transaction.currency": t.currency ?? null,
    "transaction.paymentMethod": t.paymentMethod ?? null,
    "transaction.installments": t.installments ?? null,
    "transaction.payedAt": t.payedAt ?? null,
    "transaction.createdAt": t.createdAt ?? null,
    "subscription.id": sub.id ?? null,
    "subscription.identifier": sub.identifier ?? null,
    "subscription.cycle": sub.cycle ?? null,
    "subscription.status": sub.status ?? null,
    "subscription.intervalType": sub.intervalType ?? null,
    "subscription.intervalCount": sub.intervalCount ?? null,
    "subscription.startAt": sub.startAt ?? null,
    "chargeback.id": cb.id ?? null,
    "chargeback.type": cb.type ?? null,
    "chargeback.status": cb.status ?? null,
    "chargeback.updatedAt": cb.updatedAt ?? null,
    _pii_dropped: Object.keys(p.client ?? {}).filter((k) => PII_KEYS.has(k)),
  };
}

// --------------------------------------------------------------- adapter
export class WivenWebhookAdapter implements WivenAdapter {
  get productionReady(): boolean {
    return Boolean(process.env.WIVEN_WEBHOOK_TOKEN);
  }

  async verify({
    rawBody,
  }: {
    rawBody: string;
    headers: Headers;
    secret: string | undefined;
  }): Promise<WebhookVerificationResult> {
    let payload: any;
    try {
      payload = JSON.parse(rawBody || "{}");
    } catch {
      return { ok: false, reason: "invalid_json" };
    }

    const expected = process.env.WIVEN_WEBHOOK_TOKEN;

    if (devAcceptEnabled() && !expected) {
      return { ok: true, payload };
    }
    if (!expected) {
      // env ausente -> fail closed (config pendente, não é ataque)
      return { ok: false, reason: WIVEN_TOKEN_MISSING };
    }
    if (!tokenMatches(payload?.token, expected)) {
      return { ok: false, reason: WIVEN_TOKEN_INVALID };
    }
    return { ok: true, payload };
  }

  parse(payload: unknown): NormalizedCommerceEvent {
    const p = (payload ?? {}) as any;
    const event: string | null = p.event ?? null;
    const t = p.transaction ?? {};
    const sub = p.subscription ?? null;

    const matched = matchedMatrizarProductId(p);
    const { eventType, notes } = mapWivenEvent(event, t.status, p.chargeback?.type);

    const cycle: number | null =
      sub && typeof sub.cycle === "number" ? sub.cycle : sub?.cycle ? Number(sub.cycle) : null;

    // regra de negócio Matrizar (não é evento dedicado da Wiven):
    // cycle > 1 num TRANSACTION_PAID/COMPLETED = cobrança recorrente confirmada.
    let finalEventType = eventType;
    if (eventType === "PAYMENT_APPROVED" && cycle != null && cycle > 1) {
      finalEventType = "SUBSCRIPTION_RENEWED";
      notes.push("matrizar_rule:renewal_by_cycle");
    }

    return {
      provider: "wiven",
      providerEventId: wivenEventId(p),
      providerEventName: event,
      eventType: finalEventType,
      transactionId: t.id ? String(t.id) : null,
      orderId: null, // não documentado no webhook de transação
      subscriptionId: sub?.id ? String(sub.id) : null,
      buyerEmail: p.client?.email ? normalizeEmail(String(p.client.email)) : "",
      productId: matched,
      offerId: p.offerCode ?? null,
      amount: numOrNull(t.amount),
      currency: t.currency ?? null,
      paymentStatus: mapPaymentStatus(t.status),
      occurredAt: t.payedAt ?? t.createdAt ?? null,
      rawReference: sanitizeForAudit(p),
      productModelOk: Boolean(matched),
      subscriptionCycle: cycle,
      notes,
    };
  }
}

function matchedMatrizarProductId(p: any): string | null {
  const items = Array.isArray(p?.orderItems) ? p.orderItems : [];
  for (const oi of items) {
    const id = oi?.product?.id;
    const ext = oi?.product?.externalId;
    if (isMatrizarProduct(id)) return String(id);
    if (isMatrizarProduct(ext)) return String(ext);
  }
  return null;
}

function mapPaymentStatus(
  s: string | null | undefined,
): NormalizedCommerceEvent["paymentStatus"] {
  switch ((s ?? "").toUpperCase()) {
    case "COMPLETED":
      return "approved";
    case "PENDING":
      return "pending";
    case "FAILED":
      return "failed";
    case "REFUNDED":
      return "refunded";
    case "CHARGED_BACK":
      return "chargeback";
    default:
      return "unknown";
  }
}

// --------------------------------------------------------------- factory
let _adapter: WivenAdapter | null = null;
export function getWivenAdapter(): WivenAdapter {
  if (!_adapter) _adapter = new WivenWebhookAdapter();
  return _adapter;
}
export function __setWivenAdapter(a: WivenAdapter | null) {
  _adapter = a;
}

// compat: alguns testes/imports antigos
export const PendingWivenAdapter = WivenWebhookAdapter;
