"use client";

import { useState, useTransition } from "react";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Card, CardBody } from "@/components/ui/Card";
import { IconHeart } from "@/components/ui/Icon";
import { cn } from "@/lib/cn";
import {
  alternarFavorita,
  duplicarMatriz,
  enviarFeedback,
} from "@/app/(app)/actions";

export function MatrizAcoes({ id, favorita }: { id: string; favorita: boolean }) {
  const [fav, setFav] = useState(favorita);
  const [feedbackEnviado, setFeedbackEnviado] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <button
          onClick={() => {
            const novo = !fav;
            setFav(novo);
            startTransition(() => alternarFavorita(id, novo));
          }}
          aria-pressed={fav}
          className={cn(
            "flex h-11 w-11 items-center justify-center rounded-full border transition-colors",
            fav
              ? "border-red bg-red-tint text-red"
              : "border-line bg-card text-ink-muted",
          )}
        >
          <IconHeart filled={fav} />
        </button>
        <span className="text-sm text-ink-muted">
          {fav ? "Nos favoritos" : "Adicionar aos favoritos"}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <ButtonLink href="/nova-matriz" variant="secondary" size="md">
          Nova versão
        </ButtonLink>
        <Button
          variant="secondary"
          size="md"
          disabled={pending}
          onClick={() => startTransition(() => duplicarMatriz(id))}
        >
          Duplicar
        </Button>
      </div>

      <Card>
        <CardBody className="space-y-3">
          <h2 className="text-base font-bold">Como ficou o seu bordado?</h2>
          {feedbackEnviado ? (
            <p className="text-sm font-semibold text-ok-text">
              Obrigada! O seu retorno foi registrado.
            </p>
          ) : (
            <div className="grid grid-cols-3 gap-2">
              {(
                [
                  ["😍", "Ótimo", "otimo"],
                  ["🙂", "Bom", "bom"],
                  ["😕", "Ajustei", "ajustei"],
                ] as const
              ).map(([e, t, rating]) => (
                <button
                  key={rating}
                  onClick={() => {
                    setFeedbackEnviado(t);
                    startTransition(() => enviarFeedback(id, rating));
                  }}
                  className="rounded-field border border-line bg-card p-3 text-center text-sm hover:bg-sand"
                >
                  <span className="block text-xl" aria-hidden>
                    {e}
                  </span>
                  {t}
                </button>
              ))}
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
