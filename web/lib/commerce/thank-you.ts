import { getAdminClient } from "./admin-client";
import { createAccessSession } from "./access-session";

/**
 * Resolve o parâmetro de retorno do checkout (`?t=`) — tratado como HINT de
 * lookup, nunca como autorização. O gate real é a compra APROVADA persistida
 * pelo webhook. Se aprovada + usuário provisionado, cria a sessão da página de
 * obrigado e devolve o token cru (para o cookie httpOnly).
 */
export async function mintThankYouSessionFromHint(
  hint: string | null | undefined,
): Promise<{ token: string } | { pending: true } | null> {
  const t = (hint ?? "").trim();
  if (!t || t.length > 128) return null;

  const admin = getAdminClient();
  const { data } = await admin
    .from("purchases")
    .select("id, user_id, payment_status")
    .or(`provider_transaction_id.eq.${t},provider_order_id.eq.${t}`)
    .order("created_at", { ascending: false })
    .limit(1)
    .maybeSingle();

  if (!data) return null; // webhook ainda não chegou / id desconhecido

  if (data.payment_status !== "approved" || !data.user_id) {
    return { pending: true };
  }

  // é nova conta? (sem senha ainda) — heurística: last_sign_in_at ausente
  let isNewUser = true;
  try {
    const u = await admin.auth.admin.getUserById(data.user_id);
    isNewUser = !u.data.user?.last_sign_in_at;
  } catch {
    /* mantém isNewUser=true */
  }

  const token = await createAccessSession({
    purchaseId: data.id,
    userId: data.user_id,
    isNewUser,
    provisioningStatus: isNewUser ? "provisioned" : "linked",
  });
  return { token };
}
