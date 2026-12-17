"use client";

import Link from "next/link";
import { useFormState, useFormStatus } from "react-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Field, TextInput } from "@/components/ui/Field";
import { AlertCard } from "@/components/ui/AlertCard";
import { cadastrar, type EstadoAuth } from "../actions";

function Botao() {
  const { pending } = useFormStatus();
  return (
    <button
      type="submit"
      disabled={pending}
      className="inline-flex min-h-[3.375rem] w-full items-center justify-center rounded-btn bg-red px-6 font-display text-[1.0625rem] font-bold text-white shadow-primary transition-colors hover:bg-red-dark disabled:opacity-50"
    >
      {pending ? "Criando…" : "Criar conta"}
    </button>
  );
}

export default function CadastrarPage() {
  const [estado, action] = useFormState<EstadoAuth, FormData>(cadastrar, {});

  return (
    <AuthShell
      title="Vamos começar."
      subtitle="Leva menos de um minuto."
      footer={
        <>
          Já tem conta?{" "}
          <Link href="/entrar" className="font-semibold text-red">
            Entrar
          </Link>
        </>
      }
    >
      <form action={action} className="space-y-4">
        {estado.erro ? (
          <AlertCard title="Não foi possível criar a conta">
            {estado.erro}
          </AlertCard>
        ) : null}
        {estado.aviso ? (
          <AlertCard tone="ok" title="Conta criada">
            {estado.aviso}
          </AlertCard>
        ) : null}
        <Field label="Seu nome" htmlFor="nome">
          <TextInput id="nome" name="nome" autoComplete="name" required />
        </Field>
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
        <Field label="Senha" htmlFor="senha" hint="Pelo menos 6 caracteres.">
          <TextInput
            id="senha"
            name="senha"
            type="password"
            autoComplete="new-password"
            required
          />
        </Field>
        <Botao />
      </form>
    </AuthShell>
  );
}
