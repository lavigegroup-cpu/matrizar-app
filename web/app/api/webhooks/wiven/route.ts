/**
 * Receiver de webhook da Wiven — SERVER ONLY.
 *
 *   raw request
 *   -> verify (payload.token == WIVEN_WEBHOOK_TOKEN, timing-safe)
 *   -> WivenAdapter.parse  -> NormalizedCommerceEvent
 *   -> processCommerceEvent (idempotente)
 *
 * Nunca expõe provisioning ao frontend. Responde rápido. A Wiven espera 2XX
 * para aceitar; token inválido -> 401; JSON inválido -> 400; evento válido
 * (mesmo duplicado ou sem impacto de commerce) -> 200.
 */
import { NextResponse } from "next/server";
import { getWivenAdapter } from "@/lib/commerce/wiven-adapter";
import { processCommerceEvent } from "@/lib/commerce/service";
import { audit } from "@/lib/commerce/audit";
import { wivenWebhookConfigStatus } from "@/lib/env";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  const raw = await req.text();
  const adapter = getWivenAdapter();

  const v = await adapter.verify({
    rawBody: raw,
    headers: req.headers,
    secret: process.env.WIVEN_WEBHOOK_TOKEN,
  });

  if (!v.ok) {
    await audit({
      event: "webhook_invalid_signature",
      provider: "wiven",
      errorCode: v.reason ?? "verification_failed",
    });
    if (v.reason === "invalid_json") {
      return NextResponse.json({ ok: false, reason: "invalid_json" }, { status: 400 });
    }
    // token ausente no ambiente = config pendente (não é ataque) -> 202 fail-closed
    if (v.reason === "WIVEN_WEBHOOK_TOKEN_MISSING") {
      return NextResponse.json({ ok: false, reason: v.reason }, { status: 202 });
    }
    // token presente porém inválido -> 401
    return NextResponse.json({ ok: false, reason: "unauthorized" }, { status: 401 });
  }

  let result;
  try {
    const event = adapter.parse(v.payload);
    result = await processCommerceEvent(event, raw);
  } catch (e) {
    await audit({
      event: "provider_error",
      provider: "wiven",
      errorCode: e instanceof Error ? e.message.slice(0, 120) : "parse_error",
    });
    // 200 para não provocar retries infinitos por erro nosso; webhook_events guarda o estado
    return NextResponse.json({ ok: false, reason: "processing_error" }, { status: 200 });
  }

  return NextResponse.json(
    {
      ok: true,
      handled: result.handled,
      duplicate: result.idempotentSkip,
      event_type: result.eventType,
    },
    { status: 200 },
  );
}

export function GET() {
  // health check sem segredo: confirma que a rota esta publicada e se o token
  // ja foi configurado no ambiente (nao devolve o valor).
  return NextResponse.json({
    ok: true,
    endpoint: "wiven-webhook",
    ...wivenWebhookConfigStatus(),
  });
}
