import { getAdminClient } from "./admin-client";
import { newOpaqueToken, sha256Hex } from "./hash";

const TTL_MINUTES = 45;
/** janela de tolerância para leituras após "consumo" (back-button, duplo clique). */
const CONSUMED_GRACE_MINUTES = 10;

export interface AccessSessionView {
  purchaseId: string;
  userId: string | null;
  isNewUser: boolean;
  provisioningStatus: string;
  buyerEmailMasked: string;
  entitlementActive: boolean;
}

/** Cria a sessão curta e opaca da página de obrigado. Retorna o token CRU
 *  (vai no redirect/cookie; no banco só o hash). */
export async function createAccessSession(input: {
  purchaseId: string;
  userId: string | null;
  isNewUser: boolean;
  provisioningStatus: "pending" | "provisioned" | "linked" | "error";
}): Promise<string> {
  const { token, hash } = newOpaqueToken();
  await getAdminClient()
    .from("purchase_access_sessions")
    .insert({
      token_hash: hash,
      purchase_id: input.purchaseId,
      user_id: input.userId,
      is_new_user: input.isNewUser,
      provisioning_status: input.provisioningStatus,
      expires_at: new Date(Date.now() + TTL_MINUTES * 60_000).toISOString(),
    });
  return token;
}

/** Valida um token de obrigado server-side. Nunca confia em e-mail/querystring. */
export async function resolveAccessSession(
  token: string | null | undefined,
): Promise<AccessSessionView | null> {
  if (!token) return null;
  const admin = getAdminClient();
  const hash = sha256Hex(token);

  const sess = await admin
    .from("purchase_access_sessions")
    .select("purchase_id, user_id, is_new_user, provisioning_status, expires_at, consumed_at")
    .eq("token_hash", hash)
    .maybeSingle();

  if (!sess.data) return null;
  if (new Date(sess.data.expires_at).getTime() < Date.now()) return null;
  // consumida: só vale dentro da janela de tolerância (evita reaproveitamento)
  if (sess.data.consumed_at) {
    const age = Date.now() - new Date(sess.data.consumed_at).getTime();
    if (age > CONSUMED_GRACE_MINUTES * 60_000) return null;
  }

  const purchase = await admin
    .from("purchases")
    .select("buyer_email_normalized, user_id")
    .eq("id", sess.data.purchase_id)
    .maybeSingle();

  let entitlementActive = false;
  const uid = sess.data.user_id ?? purchase.data?.user_id ?? null;
  if (uid) {
    const ent = await admin.rpc("has_active_entitlement", {
      p_user: uid,
      p_product: "matrizar",
    });
    entitlementActive = Boolean(ent.data);
  }

  return {
    purchaseId: sess.data.purchase_id,
    userId: uid,
    isNewUser: sess.data.is_new_user,
    provisioningStatus: sess.data.provisioning_status,
    buyerEmailMasked: maskEmail(purchase.data?.buyer_email_normalized ?? ""),
    entitlementActive,
  };
}

/** Marca a sessão como consumida (chamado ao gerar o link de definir senha). */
export async function consumeAccessSession(token: string | null | undefined): Promise<void> {
  if (!token) return;
  await getAdminClient()
    .from("purchase_access_sessions")
    .update({ consumed_at: new Date().toISOString() })
    .eq("token_hash", sha256Hex(token))
    .is("consumed_at", null);
}

export function maskEmail(email: string): string {
  const [u, d] = email.split("@");
  if (!d) return "•••";
  const head = u.length <= 2 ? u[0] ?? "•" : u.slice(0, 2);
  return `${head}${"•".repeat(Math.max(1, u.length - 2))}@${d}`;
}
