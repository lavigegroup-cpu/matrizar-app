/**
 * Guarda de env. Garante que segredos server-only NUNCA vazem via NEXT_PUBLIC_*.
 * Importar em código server-only (route handlers / server actions de commerce).
 */

const FORBIDDEN_PUBLIC = [
  "NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY",
  "NEXT_PUBLIC_SERVICE_ROLE_KEY",
  "NEXT_PUBLIC_WIVEN_WEBHOOK_SECRET",
  "NEXT_PUBLIC_WIVEN_WEBHOOK_TOKEN",
];

export function assertServerSecretsAreServerOnly(): void {
  for (const k of FORBIDDEN_PUBLIC) {
    if (process.env[k]) {
      throw new Error(
        `Variável proibida encontrada: ${k}. Segredo não pode ser NEXT_PUBLIC_*.`,
      );
    }
  }
}

export function requiredServerEnv(): {
  ok: boolean;
  missing: string[];
} {
  const need = ["NEXT_PUBLIC_SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"];
  // Wiven so e' obrigatorio quando rodando de verdade: sem o token o webhook
  // responde 202 e nada e' processado (fail-closed), entao em producao ele conta
  // como config faltando.
  if (process.env.NODE_ENV === "production") need.push("WIVEN_WEBHOOK_TOKEN");
  const missing = need.filter((k) => !process.env[k]);
  return { ok: missing.length === 0, missing };
}

/** Status (sem segredo) da config do webhook Wiven — usado em health checks. */
export function wivenWebhookConfigStatus(): {
  token_configured: boolean;
  dev_accept_active: boolean;
  production: boolean;
} {
  const production = process.env.NODE_ENV === "production";
  return {
    token_configured: Boolean(process.env.WIVEN_WEBHOOK_TOKEN),
    dev_accept_active: !production && process.env.WIVEN_WEBHOOK_DEV_ACCEPT === "1",
    production,
  };
}

export const APP_URL =
  process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
