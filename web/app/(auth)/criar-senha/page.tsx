"use client";

import { useFormState, useFormStatus } from "react-dom";
import { AuthShell } from "@/components/auth/AuthShell";
import { Field, TextInput } from "@/components/ui/Field";
import { AlertCard } from "@/components/ui/AlertCard";
import { definirSenha, type EstadoAuth } from "../actions";

function Botao() {
  const { pending } = useFormStatus();
  return (
    <button
      type="submit"
      disabled={pending}
      className="inline-flex min-h-[3.375rem] w-full items-center justify-center rounded-btn bg-red px-6 font-display text-[1.0625rem] font-bold text-white shadow-primary transition-colors hover:bg-red-dark disabled:opacity-50"
    >
      {pending ? "Salvando…" : "Criar senha e continuar"}
    </button>
  );
}

export default function CriarSenhaPage() {
  const [estado, action] = useFormState<EstadoAuth, FormData>(definirSenha, {});

  return (
    <AuthShell
      title="Crie sua senha"
      subtitle="É com ela que você vai entrar na Matrizar a partir de agora."
      footer={<span>© 2026 Matrizar</span>}
    >
      <form action={action} className="space-y-4">
        {estado.erro ? (
          <AlertCard title="Não foi possível salvar">{estado.erro}</AlertCard>
        ) : null}
        <Field label="Nova senha" htmlFor="senha">
          <TextInput
            id="senha"
            name="senha"
            type="password"
            autoComplete="new-password"
            minLength={8}
            required
          />
        </Field>
        <Field label="Confirmar senha" htmlFor="confirmar">
          <TextInput
            id="confirmar"
            name="confirmar"
            type="password"
            autoComplete="new-password"
            minLength={8}
            required
          />
        </Field>
        <Botao />
      </form>
    </AuthShell>
  );
}
