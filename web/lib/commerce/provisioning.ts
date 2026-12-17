import { getAdminClient } from "./admin-client";
import { normalizeEmail } from "./types";

export interface ProvisionResult {
  userId: string;
  isNewUser: boolean;
}

/**
 * Localiza (ou cria) o usuário Supabase pelo e-mail da compra.
 *  - e-mail já existe  -> reutiliza o mesmo user_id (NUNCA sobrescreve senha/e-mail).
 *  - e-mail não existe -> cria usuário SEM senha (usuário define depois via link seguro).
 * Só server-side, service role.
 */
export async function findOrCreateUser(rawEmail: string): Promise<ProvisionResult> {
  const email = normalizeEmail(rawEmail);
  if (!email || !email.includes("@")) {
    throw new Error("buyer_email inválido");
  }
  const admin = getAdminClient();

  const found = await findUserByEmail(email);
  if (found) return { userId: found, isNewUser: false };

  const created = await admin.auth.admin.createUser({
    email,
    email_confirm: true, // compra aprovada = e-mail considerado verificado
    user_metadata: { source: "wiven_purchase" },
  });
  if (created.error || !created.data.user) {
    // corrida: outro webhook criou no meio -> tenta achar de novo
    const again = await findUserByEmail(email);
    if (again) return { userId: again, isNewUser: false };
    throw new Error(`createUser falhou: ${created.error?.message ?? "desconhecido"}`);
  }
  return { userId: created.data.user.id, isNewUser: true };
}

async function findUserByEmail(email: string): Promise<string | null> {
  const admin = getAdminClient();
  // listUsers é paginado; para volumes iniciais 1 página basta. Filtra por e-mail.
  for (let page = 1; page <= 20; page++) {
    const res = await admin.auth.admin.listUsers({ page, perPage: 200 });
    if (res.error) break;
    const hit = res.data.users.find(
      (u) => (u.email ?? "").toLowerCase() === email,
    );
    if (hit) return hit.id;
    if (res.data.users.length < 200) break;
  }
  return null;
}

/**
 * Gera um link de ação seguro do Supabase para o usuário definir a própria senha.
 * `recovery` funciona tanto para conta nova (sem senha) quanto para reset.
 * Retorna a URL que o front redireciona para /auth/callback -> /criar-senha.
 */
export async function generateSetPasswordLink(
  email: string,
  redirectTo: string,
): Promise<string> {
  const admin = getAdminClient();
  const { data, error } = await admin.auth.admin.generateLink({
    type: "recovery",
    email: normalizeEmail(email),
    options: { redirectTo },
  });
  if (error || !data?.properties?.action_link) {
    throw new Error(`generateLink falhou: ${error?.message ?? "sem action_link"}`);
  }
  return data.properties.action_link;
}

/** Garante linha em profiles (id = auth user) — o app depende dela. */
export async function ensureProfile(userId: string, email: string): Promise<void> {
  const admin = getAdminClient();
  await admin
    .from("profiles")
    .upsert(
      { id: userId, email: normalizeEmail(email) },
      { onConflict: "id", ignoreDuplicates: true },
    );
}
