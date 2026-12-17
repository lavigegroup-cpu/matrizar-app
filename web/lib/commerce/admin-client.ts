/**
 * Cliente Supabase SERVICE ROLE — server-only.
 * Nunca importado por Client Components. A chave só existe em
 * SUPABASE_SERVICE_ROLE_KEY (jamais NEXT_PUBLIC_*).
 */
import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import type { Database } from "@/lib/database.types";

// guard server-only (sem depender do pacote `server-only`)
if (typeof window !== "undefined") {
  throw new Error("lib/commerce/admin-client.ts nao pode ser importado no cliente");
}

let _admin: SupabaseClient<Database> | null = null;

export function getAdminClient(): SupabaseClient<Database> {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !key) {
    throw new Error(
      "SUPABASE_SERVICE_ROLE_KEY / NEXT_PUBLIC_SUPABASE_URL ausentes (server-only).",
    );
  }
  if (!_admin) {
    _admin = createClient<Database>(url, key, {
      auth: { autoRefreshToken: false, persistSession: false },
    });
  }
  return _admin;
}

export function hasServiceRole(): boolean {
  return Boolean(process.env.SUPABASE_SERVICE_ROLE_KEY);
}
