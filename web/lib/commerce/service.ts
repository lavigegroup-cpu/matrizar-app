import { getAdminClient } from "./admin-client";
import { audit } from "./audit";
import { claimEvent, markEvent } from "./idempotency";
import {
  activateEntitlement,
  revokeEntitlementIfSource,
  setEntitlementPeriod,
} from "./entitlement";
import {
  ensureProfile,
  findOrCreateUser,
} from "./provisioning";
import { createAccessSession } from "./access-session";
import { planForOffer } from "./wiven-plan-map";
import type {
  CommerceProcessResult,
  NormalizedCommerceEvent,
} from "./types";

/**
 * Ponto único de entrada. Idempotente. Nunca lança para o webhook (retorna
 * resultado; a rota decide o HTTP). O provisionamento é feito só em
 * PAYMENT_APPROVED / SUBSCRIPTION_RENEWED.
 */
export async function processCommerceEvent(
  ev: NormalizedCommerceEvent,
  rawBody: string,
): Promise<CommerceProcessResult> {
  const base: CommerceProcessResult = {
    handled: false,
    idempotentSkip: false,
    eventType: ev.eventType,
  };

  await audit({
    event: "webhook_received",
    provider: ev.provider,
    transactionId: ev.transactionId,
    detail: { eventType: ev.eventType, providerEventName: ev.providerEventName },
  });

  const claim = await claimEvent(ev, rawBody);
  if (!claim.fresh) {
    await audit({
      event: "webhook_duplicate",
      provider: ev.provider,
      transactionId: ev.transactionId,
    });
    return { ...base, idempotentSkip: true, handled: true };
  }

  try {
    let res: CommerceProcessResult;
    switch (ev.eventType) {
      case "PAYMENT_APPROVED":
        res = await handleApproved(ev);
        break;
      case "SUBSCRIPTION_RENEWED":
        res = await handleRenewed(ev);
        break;
      case "PAYMENT_PENDING":
        res = await handlePending(ev);
        break;
      case "PAYMENT_FAILED":
        res = await handleFailed(ev);
        break;
      case "REFUND_CONFIRMED":
        res = await handleRefundLike(ev, "refund");
        break;
      case "CHARGEBACK_CONFIRMED":
        res = await handleRefundLike(ev, "chargeback");
        break;
      case "SUBSCRIPTION_CANCELED":
        res = await handleCanceled(ev);
        break;
      case "SUBSCRIPTION_EXPIRED":
        res = await handleExpired(ev);
        break;
      default:
        await markEvent(claim.webhookEventId, "ignored", "UNKNOWN_EVENT_TYPE");
        await audit({
          event: "webhook_ignored",
          provider: ev.provider,
          transactionId: ev.transactionId,
          detail: {
            reason: "UNKNOWN_EVENT_TYPE",
            providerEventName: ev.providerEventName,
            notes: ev.notes ?? [],
          },
        });
        return { ...base, handled: true };
    }
    await markEvent(claim.webhookEventId, "processed");
    await audit({
      event: "webhook_processed",
      provider: ev.provider,
      transactionId: ev.transactionId,
      userId: res.userId ?? null,
      purchaseId: res.purchaseId ?? null,
      entitlementStatus: res.entitlementStatus ?? null,
      detail: { eventType: ev.eventType },
    });
    return { ...base, ...res, handled: true };
  } catch (e) {
    const code = e instanceof Error ? e.message.slice(0, 120) : "unknown";
    await markEvent(claim.webhookEventId, "error", code);
    await audit({
      event: "provider_error",
      provider: ev.provider,
      transactionId: ev.transactionId,
      errorCode: code,
    });
    return { ...base, error: code };
  }
}

// ------------------------------------------------------------- handlers
async function upsertPurchase(ev: NormalizedCommerceEvent, patch: Record<string, unknown> = {}) {
  const admin = getAdminClient();
  const { data, error } = await admin
    .from("purchases")
    .upsert(
      {
        provider: ev.provider,
        provider_transaction_id: ev.transactionId ?? ev.providerEventId,
        provider_order_id: ev.orderId ?? null,
        provider_subscription_id: ev.subscriptionId ?? null,
        buyer_email_normalized: ev.buyerEmail,
        product_id: ev.productId ?? null,
        offer_id: ev.offerId ?? null,
        amount: ev.amount ?? null,
        currency: ev.currency ?? null,
        provider_payment_status: ev.providerEventName ?? null,
        purchased_at: ev.occurredAt ?? null,
        raw_reference: (ev.rawReference ?? null) as never,
        ...patch,
      },
      { onConflict: "provider,provider_transaction_id" },
    )
    .select("id, user_id")
    .single();
  if (error || !data) throw new Error(`purchase upsert: ${error?.message ?? "sem retorno"}`);
  await audit({
    event: "purchase_upserted",
    provider: ev.provider,
    transactionId: ev.transactionId,
    purchaseId: data.id,
  });
  return data;
}

async function handleApproved(ev: NormalizedCommerceEvent): Promise<CommerceProcessResult> {
  // spec 16 (transaction sem client.email) — não provisiona.
  if (!ev.buyerEmail) {
    const purchase = await upsertPurchase(ev, { payment_status: "approved" });
    await audit({
      event: "webhook_ignored",
      provider: ev.provider,
      transactionId: ev.transactionId,
      purchaseId: purchase.id,
      errorCode: "MISSING_BUYER_EMAIL",
    });
    return { handled: true, idempotentSkip: false, eventType: ev.eventType, purchaseId: purchase.id };
  }

  // spec 13 — só provisiona se o produto for o Matrizar (orderItems[].product.id).
  if (ev.productModelOk === false) {
    const purchase = await upsertPurchase(ev, { payment_status: "approved" });
    await audit({
      event: "webhook_ignored",
      provider: ev.provider,
      transactionId: ev.transactionId,
      purchaseId: purchase.id,
      errorCode: "PRODUCT_MISMATCH",
      detail: { offerCode: ev.offerId, notes: ev.notes ?? [] },
    });
    return { handled: true, idempotentSkip: false, eventType: ev.eventType, purchaseId: purchase.id };
  }

  // spec 14 — oferta -> plano central; desconhecida = sem plano arbitrário.
  const planKey = planForOffer(ev.offerId);
  if (!planKey && ev.offerId) {
    await audit({
      event: "webhook_ignored",
      provider: ev.provider,
      transactionId: ev.transactionId,
      errorCode: "UNKNOWN_OFFER",
      detail: { offerCode: ev.offerId },
    });
  }

  const purchase = await upsertPurchase(ev, {
    payment_status: "approved",
    approved_at: new Date().toISOString(),
  });

  const prov = await findOrCreateUser(ev.buyerEmail);
  await ensureProfile(prov.userId, ev.buyerEmail);
  await getAdminClient()
    .from("purchases")
    .update({ user_id: prov.userId })
    .eq("id", purchase.id);

  await audit({
    event: prov.isNewUser ? "account_provisioned" : "existing_account_linked",
    provider: ev.provider,
    transactionId: ev.transactionId,
    userId: prov.userId,
    purchaseId: purchase.id,
  });

  const subId = await upsertSubscriptionIfAny(ev, prov.userId);
  // spec 21 — Wiven NÃO envia currentPeriodEnd; parse() nunca põe isso no
  // rawReference, então aqui vira null. Um provider que forneça o período
  // continua honrado (não inventamos data, só usamos a que veio).
  await activateEntitlement({
    userId: prov.userId,
    planKey: planKey ?? null,
    validUntil: periodEndFromEvent(ev),
    sourcePurchaseId: purchase.id,
    sourceSubscriptionId: subId,
  });
  await audit({
    event: "entitlement_activated",
    userId: prov.userId,
    purchaseId: purchase.id,
    entitlementStatus: "ACTIVE",
    transactionId: ev.transactionId,
  });

  const token = await createAccessSession({
    purchaseId: purchase.id,
    userId: prov.userId,
    isNewUser: prov.isNewUser,
    provisioningStatus: prov.isNewUser ? "provisioned" : "linked",
  });

  return {
    handled: true,
    idempotentSkip: false,
    eventType: ev.eventType,
    purchaseId: purchase.id,
    userId: prov.userId,
    isNewUser: prov.isNewUser,
    entitlementStatus: "ACTIVE",
    accessSessionToken: token,
  };
}

async function handleRenewed(ev: NormalizedCommerceEvent): Promise<CommerceProcessResult> {
  const purchase = await upsertPurchase(ev, { payment_status: "approved" });
  let userId = purchase.user_id;
  if (!userId && ev.buyerEmail) {
    const p = await findOrCreateUser(ev.buyerEmail);
    userId = p.userId;
    await getAdminClient().from("purchases").update({ user_id: userId }).eq("id", purchase.id);
  }
  if (!userId) throw new Error("renovação sem usuário resolvível");
  if (ev.productModelOk === false) {
    await audit({
      event: "webhook_ignored",
      provider: ev.provider,
      transactionId: ev.transactionId,
      purchaseId: purchase.id,
      errorCode: "PRODUCT_MISMATCH",
    });
    return { handled: true, idempotentSkip: false, eventType: ev.eventType, purchaseId: purchase.id, userId };
  }
  const subId = await upsertSubscriptionIfAny(ev, userId);
  // cobrança recorrente confirmada (cycle > 1) — mantém acesso. Wiven não manda
  // período; se o provider mandar, honra; senão null.
  await activateEntitlement({
    userId,
    planKey: planForOffer(ev.offerId) ?? null,
    validUntil: periodEndFromEvent(ev),
    sourcePurchaseId: purchase.id,
    sourceSubscriptionId: subId,
  });
  await audit({
    event: "entitlement_activated",
    userId,
    purchaseId: purchase.id,
    entitlementStatus: "ACTIVE",
    transactionId: ev.transactionId,
    detail: { renewal: true, cycle: ev.subscriptionCycle ?? null },
  });
  return {
    handled: true, idempotentSkip: false, eventType: ev.eventType,
    purchaseId: purchase.id, userId, entitlementStatus: "ACTIVE",
  };
}

async function handlePending(ev: NormalizedCommerceEvent): Promise<CommerceProcessResult> {
  const p = await upsertPurchase(ev, { payment_status: "pending" });
  return { handled: true, idempotentSkip: false, eventType: ev.eventType, purchaseId: p.id };
}

async function handleFailed(ev: NormalizedCommerceEvent): Promise<CommerceProcessResult> {
  const p = await upsertPurchase(ev, { payment_status: "failed" });
  // nunca cria entitlement; sem política de grace period inventada.
  return { handled: true, idempotentSkip: false, eventType: ev.eventType, purchaseId: p.id };
}

async function handleRefundLike(
  ev: NormalizedCommerceEvent,
  kind: "refund" | "chargeback",
): Promise<CommerceProcessResult> {
  const p = await upsertPurchase(ev, {
    payment_status: kind === "refund" ? "refunded" : "chargeback",
    ...(kind === "refund"
      ? { refunded_at: new Date().toISOString() }
      : { chargeback_at: new Date().toISOString() }),
  });
  let status: CommerceProcessResult["entitlementStatus"];
  if (p.user_id) {
    const revoked = await revokeEntitlementIfSource(p.user_id, p.id, kind);
    status = revoked ? "REVOKED" : undefined;
    if (revoked) {
      await audit({
        event: "entitlement_revoked",
        userId: p.user_id,
        purchaseId: p.id,
        entitlementStatus: "REVOKED",
        transactionId: ev.transactionId,
        detail: { reason: kind },
      });
    }
  }
  return {
    handled: true, idempotentSkip: false, eventType: ev.eventType,
    purchaseId: p.id, userId: p.user_id ?? undefined, entitlementStatus: status,
  };
}

async function handleCanceled(ev: NormalizedCommerceEvent): Promise<CommerceProcessResult> {
  const admin = getAdminClient();
  const periodEnd = periodEndFromEvent(ev);
  if (ev.subscriptionId) {
    await admin
      .from("subscriptions")
      .update({
        status: "cancelada",
        cancel_at_period_end: Boolean(periodEnd),
        canceled_at: new Date().toISOString(),
        ...(periodEnd ? { current_period_end: periodEnd, expires_at: periodEnd } : {}),
      })
      .eq("provider", ev.provider)
      .eq("provider_subscription_id", ev.subscriptionId);
  }
  // acesso mantido até current_period_end quando a Wiven fornecer; senão inalterado.
  const p = await purchaseByTxn(ev);
  if (p?.user_id && periodEnd) {
    await setEntitlementPeriod(p.user_id, periodEnd);
  }
  return {
    handled: true, idempotentSkip: false, eventType: ev.eventType,
    userId: p?.user_id ?? undefined,
  };
}

async function handleExpired(ev: NormalizedCommerceEvent): Promise<CommerceProcessResult> {
  const p = await purchaseByTxn(ev);
  if (p?.user_id) {
    await getAdminClient()
      .from("entitlements")
      .update({ status: "EXPIRED" })
      .eq("user_id", p.user_id)
      .eq("product_key", "matrizar");
  }
  return {
    handled: true, idempotentSkip: false, eventType: ev.eventType,
    userId: p?.user_id ?? undefined, entitlementStatus: "EXPIRED",
  };
}

// ------------------------------------------------------------- helpers
async function purchaseByTxn(ev: NormalizedCommerceEvent) {
  const { data } = await getAdminClient()
    .from("purchases")
    .select("id, user_id")
    .eq("provider", ev.provider)
    .eq("provider_transaction_id", ev.transactionId ?? ev.providerEventId)
    .maybeSingle();
  return data;
}

async function upsertSubscriptionIfAny(
  ev: NormalizedCommerceEvent,
  userId: string,
): Promise<string | null> {
  if (!ev.subscriptionId) return null;
  const admin = getAdminClient();
  const raw = ev.rawReference ?? {};
  // status BRUTO do provider — informativo apenas. A Wiven manda
  // subscription.status=INACTIVE ja no 1o TRANSACTION_PAID (cycle 1); isso NAO e'
  // cancelamento. Esta funcao so roda em pagamento confirmado (PAID+COMPLETED ->
  // PAYMENT_APPROVED / SUBSCRIPTION_RENEWED), entao a assinatura interna fica
  // "ativa" para fins de acesso. Revogacao vem SO de TRANSACTION_REFUNDED /
  // TRANSACTION_CHARGED_BACK. `CANCELED` tambem nao derruba aqui nem inventa periodo.
  const subStatusRaw = String((raw as any)["subscription.status"] ?? "").toUpperCase();
  const { data } = await admin
    .from("subscriptions")
    .upsert(
      {
        user_id: userId,
        provider: ev.provider,
        provider_subscription_id: ev.subscriptionId,
        product_id: ev.productId ?? null,
        offer_id: ev.offerId ?? null,
        status: "ativa",
        started_at:
          ((raw as any)["subscription.startAt"] as string | undefined) ??
          ev.occurredAt ??
          new Date().toISOString(),
        current_period_start: ev.occurredAt ?? new Date().toISOString(),
        cancel_at_period_end: false, // sem período final documentado -> não assumir
        interval_type: ((raw as any)["subscription.intervalType"] as string | null) ?? null,
        interval_count:
          ((raw as any)["subscription.intervalCount"] as number | null) ?? null,
        cycle: ev.subscriptionCycle ?? null,
      } as never,
      { onConflict: "provider,provider_subscription_id" },
    )
    .select("id")
    .single();
  if (data?.id) {
    await audit({
      event: "subscription_updated",
      userId,
      transactionId: ev.transactionId,
      detail: {
        subscriptionId: ev.subscriptionId,
        cycle: ev.subscriptionCycle ?? null,
        provider_subscription_status: subStatusRaw || null,
      },
    });
  }
  return data?.id ?? null;
}

/** Só usa data que o provider fornecer. Não inventa período. */
function periodEndFromEvent(ev: NormalizedCommerceEvent): string | null {
  const r = ev.rawReference ?? {};
  const cands = [
    (r as any).current_period_end,
    (r as any).period_end,
    (r as any).next_charge_at,
    (r as any).expires_at,
    (r as any).valid_until,
  ];
  for (const c of cands) {
    if (c && !Number.isNaN(Date.parse(String(c)))) return new Date(String(c)).toISOString();
  }
  return null;
}
