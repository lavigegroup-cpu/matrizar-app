"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { createClient } from "@/lib/supabase/server";

export type EstadoAuth = { erro?: string; aviso?: string };

export async function entrar(
  _prev: EstadoAuth,
  formData: FormData,
): Promise<EstadoAuth> {
  const email = String(formData.get("email") ?? "").trim();
  const senha = String(formData.get("senha") ?? "");

  if (!email || !senha) return { erro: "Preencha e-mail e senha." };

  const supabase = createClient();
  const { error } = await supabase.auth.signInWithPassword({ email, password: senha });

  if (error) {
    return { erro: "E-mail ou senha incorretos." };
  }

  revalidatePath("/", "layout");
  redirect("/dashboard");
}

export async function cadastrar(
  _prev: EstadoAuth,
  formData: FormData,
): Promise<EstadoAuth> {
  const nome = String(formData.get("nome") ?? "").trim();
  const email = String(formData.get("email") ?? "").trim();
  const senha = String(formData.get("senha") ?? "");

  if (!nome || !email || !senha) return { erro: "Preencha todos os campos." };
  if (senha.length < 6) return { erro: "A senha precisa de pelo menos 6 caracteres." };

  const supabase = createClient();
  const { data, error } = await supabase.auth.signUp({
    email,
    password: senha,
    options: { data: { name: nome } },
  });

  if (error) {
    return {
      erro: "Não foi possível criar a conta agora. Tente outro e-mail ou fale com a gente.",
    };
  }

  if (!data.session) {
    return {
      aviso:
        "Conta criada! Confirme o seu e-mail pelo link que enviamos e depois é só entrar.",
    };
  }

  revalidatePath("/", "layout");
  redirect("/onboarding");
}

export async function sair() {
  const supabase = createClient();
  await supabase.auth.signOut();
  revalidatePath("/", "layout");
  redirect("/entrar");
}

/** Define a senha do usuário já autenticado via link seguro (recovery/invite). */
export async function definirSenha(
  _prev: EstadoAuth,
  formData: FormData,
): Promise<EstadoAuth> {
  const senha = String(formData.get("senha") ?? "");
  const conf = String(formData.get("confirmar") ?? "");
  if (senha.length < 8) return { erro: "A senha precisa de pelo menos 8 caracteres." };
  if (senha !== conf) return { erro: "As senhas não conferem." };

  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) return { erro: "Seu link expirou. Peça um novo na página de acesso." };

  const { error } = await supabase.auth.updateUser({ password: senha });
  if (error) return { erro: "Não foi possível salvar a senha. Tente novamente." };

  const { data: perfil } = await supabase
    .from("profiles")
    .select("onboarding_done")
    .eq("id", user.id)
    .maybeSingle();

  revalidatePath("/", "layout");
  redirect(perfil?.onboarding_done ? "/dashboard" : "/onboarding");
}

/** Envia e-mail de recuperação de senha. */
export async function recuperarSenha(
  _prev: EstadoAuth,
  formData: FormData,
): Promise<EstadoAuth> {
  const email = String(formData.get("email") ?? "").trim().toLowerCase();
  if (!email) return { erro: "Informe o seu e-mail." };
  const origin = process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
  const supabase = createClient();
  await supabase.auth.resetPasswordForEmail(email, {
    redirectTo: `${origin}/auth/callback?next=${encodeURIComponent("/criar-senha")}`,
  });
  // resposta neutra (não revela se o e-mail existe)
  return { aviso: "Se houver uma conta com esse e-mail, enviamos um link para redefinir a senha." };
}
