import { getAdminClient } from "./admin-client";
import type { NormalizedCommerceEvent } from "./types";
import { payloadHash } from "./hash";

export interface IdempotencyClaim {
  /** true = este processo é o dono do evento (deve processar). */
  fresh: boolean;
  webhookEventId: string;
  previousStatus?: string;
}

/**
 * Reivindica o processamento de um evento. UNIQUE(provider, provider_event_id)
 * garante que dois webhooks simultâneos não processem o mesmo evento.
 */
export async function claimEvent(
  ev: NormalizedCommerceEvent,
  rawBody: string,
): Promise<IdempotencyClaim> {
  const admin = getAdminClient();
  const row = {
    provider: ev.provider,
    provider_event_id: ev.providerEventId,
    event_type: ev.eventType,
    provider_event_name: ev.providerEventName ?? null,
    transaction_id: ev.transactionId,
    payload_hash: payloadHash(rawBody),
    processing_status: "received" as const,
  };

  const ins = await admin
    .from("webhook_events")
    .insert(row)
    .select("id, processing_status")
    .single();

  if (!ins.error && ins.data) {
    return { fresh: true, webhookEventId: ins.data.id };
  }

  // 23505 = unique_violation -> já existe: não reprocessa.
  const existing = await admin
    .from("webhook_events")
    .select("id, processing_status")
    .eq("provider", ev.provider)
    .eq("provider_event_id", ev.providerEventId)
    .single();

  return {
    fresh: false,
    webhookEventId: existing.data?.id ?? "",
    previousStatus: existing.data?.processing_status,
  };
}

export async function markEvent(
  webhookEventId: string,
  status: "processed" | "ignored" | "error",
  errorCode?: string,
): Promise<void> {
  if (!webhookEventId) return;
  await getAdminClient()
    .from("webhook_events")
    .update({
      processing_status: status,
      processed_at: new Date().toISOString(),
      error_code: errorCode ?? null,
    })
    .eq("id", webhookEventId);
}
