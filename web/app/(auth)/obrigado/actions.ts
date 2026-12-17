"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import {
  consumeAccessSession,
  resolveAccessSession,
} from "@/lib/commerce/access-session";
import { generateSetPasswordLink } from "@/lib/commerce/provisioning";
import { getAdminClient } from "@/lib/commerce/admin-client";
import { audit } from "@/lib/commerce/audit";

const COOKIE = "mtz_thx";

/**
 * Gera o link seguro do Supabase para o usuário definir a própria senha e
 * redireciona para ele. Nunca gera senha temporária legível.
 */
export async function iniciarCriacaoSenha() {
  const token = cookies().get(COOKIE)?.value ?? null;
  const sess = await resolveAccessSession(token);
  if (!sess?.userId) {
    redirect("/entrar?erro=sessao_expirada");
  }

  const admin = getAdminClient();
  const u = await admin.auth.admin.getUserById(sess.userId);
  const email = u.data.user?.email;
  if (!email) {
    redirect("/entrar?erro=conta_incompleta");
  }

  const origin =
    process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
  const link = await generateSetPasswordLink(
    email,
    `${origin}/auth/callback?next=${encodeURIComponent("/criar-senha")}`,
  );

  await consumeAccessSession(token);
  await audit({
    event: "existing_account_linked",
    userId: sess.userId,
    purchaseId: sess.purchaseId,
    detail: { action: "set_password_link_generated" },
  });

  redirect(link);
}
