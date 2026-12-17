"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useFormState, useFormStatus } from "react-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Field, TextInput } from "@/components/ui/Field";
import { AlertCard } from "@/components/ui/AlertCard";
import { entrar, recuperarSenha, type EstadoAuth } from "../actions";

function Botao({ rotulo, pendente }: { rotulo: string; pendente: string }) {
  const { pending } = useFormStatus();
  return (
    <button
      type="submit"
      disabled={pending}
      className="inline-flex min-h-[3.375rem] w-full items-center justify-center rounded-btn bg-red px-6 font-display text-[1.0625rem] font-bold text-white shadow-primary transition-colors hover:bg-red-dark disabled:opacity-50"
    >
      {pending ? pendente : rotulo}
    </button>
  );
}

const ERROS_URL: Record<string, string> = {
  link_invalido: "O link de acesso expirou ou já foi usado. Entre com a sua senha.",
  sessao_expirada: "A sua sessão expirou. Entre novamente.",
  conta_incompleta: "Não encontramos a sua conta. Fale com o suporte se o problema continuar.",
};

export default function EntrarPage() {
  return (
    <Suspense fallback={null}>
      <EntrarInner />
    </Suspense>
  );
}

function EntrarInner() {
  const params = useSearchParams();
  const erroUrl = ERROS_URL[params.get("erro") ?? ""];

  // primeiro_acesso=1 -> comprador vindo da /obrigado sem senha ainda.
  // reset=1 -> "esqueci a senha" com formulário já aberto.
  // Ambos usam o MESMO backend (recuperarSenha): link seguro do Supabase Auth.
  const primeiroInicial = params.get("primeiro_acesso") === "1";
  const [modoRecuperar, setModoRecuperar] = useState(
    primeiroInicial || params.get("reset") === "1",
  );
  const [primeiroAcesso, setPrimeiroAcesso] = useState(primeiroInicial);

  const [estado, action] = useFormState<EstadoAuth, FormData>(entrar, {});
  const [rec, recAction] = useFormState<EstadoAuth, FormData>(recuperarSenha, {});

  const recTitulo = primeiroAcesso ? "Crie seu acesso" : "Recuperar acesso";
  const recSubtitulo = primeiroAcesso
    ? "Digite o mesmo e-mail usado na compra. Vamos enviar um link seguro para você definir sua senha."
    : "Informe o seu e-mail e enviamos um link para você criar uma nova senha.";
  const recLabel = primeiroAcesso ? "E-mail usado na compra" : "E-mail";
  const recBotao = primeiroAcesso ? "Enviar meu link de acesso" : "Enviar link";
  // Resposta sempre neutra — nunca revela se a conta existe.
  const recAviso = primeiroAcesso
    ? "Se houver um acesso vinculado a esse e-mail, enviaremos o link em instantes."
    : rec.aviso;

  return (
    <AuthShell
      title={modoRecuperar ? recTitulo : "Que bom te ver."}
      subtitle={modoRecuperar ? recSubtitulo : "Entre para preparar as suas matrizes."}
      footer={
        <>
          Ainda não tem conta?{" "}
          <Link href="/cadastrar" className="font-semibold text-red">
            Comece hoje
          </Link>
        </>
      }
    >
      {modoRecuperar ? (
        <form action={recAction} className="space-y-4">
          {rec.aviso ? (
            <AlertCard tone="ok" title="Verifique o seu e-mail">
              {recAviso}
            </AlertCard>
          ) : null}
          {rec.erro ? (
            <AlertCard title="Não foi possível continuar">{rec.erro}</AlertCard>
          ) : null}
          <Field label={recLabel} htmlFor="rec-email">
            <TextInput
              id="rec-email"
              name="email"
              type="email"
              inputMode="email"
              autoComplete="email"
              required
            />
          </Field>
          <Botao rotulo={recBotao} pendente="Enviando…" />
          <button
            type="button"
            onClick={() => {
              setModoRecuperar(false);
              setPrimeiroAcesso(false);
            }}
            className="w-full py-1 text-center text-sm font-semibold text-red"
          >
            Voltar para entrar
          </button>
        </form>
      ) : (
        <form action={action} className="space-y-4">
          {erroUrl ? <AlertCard title="Não foi possível entrar">{erroUrl}</AlertCard> : null}
          {estado.erro ? (
            <AlertCard title="Não foi possível entrar">{estado.erro}</AlertCard>
          ) : null}
          <Field label="E-mail" htmlFor="email">
            <TextInput
              id="email"
              name="email"
              type="email"
              inputMode="email"
              autoComplete="email"
              required
            />
          </Field>
          <Field label="Senha" htmlFor="senha">
            <TextInput
              id="senha"
              name="senha"
              type="password"
              autoComplete="current-password"
              required
            />
          </Field>
          <Botao rotulo="Entrar" pendente="Entrando…" />
          <button
            type="button"
            onClick={() => {
              setModoRecuperar(true);
              setPrimeiroAcesso(false);
            }}
            className="w-full py-1 text-center text-sm font-semibold text-red"
          >
            Esqueci minha senha
          </button>
        </form>
      )}
    </AuthShell>
  );
}
