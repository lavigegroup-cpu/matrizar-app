"use client";

import { useMemo, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Field, Select } from "@/components/ui/Field";
import { IconWarning } from "@/components/ui/Icon";
import { RadioCard } from "@/components/ui/RadioCard";
import { useCatalogo } from "@/components/CatalogProvider";
import { formatosDisponiveis } from "@/lib/ui-constants";
import type { Formato } from "@/lib/types";
import { useWizard } from "@/store/wizard";

export function StepMaquina({ modeloIdPadrao }: { modeloIdPadrao: string | null }) {
  const s = useWizard();
  const { marcas, modelos } = useCatalogo();
  const [trocar, setTrocar] = useState(false);

  const modeloSalvo = modelos.find((m) => m.id === modeloIdPadrao);
  const marcaSalva = modeloSalvo
    ? marcas.find((b) => b.id === modeloSalvo.marcaId)
    : undefined;
  const usandoSalva = !trocar && s.modeloId === modeloIdPadrao && !!modeloSalvo;

  const modelosDaMarca = useMemo(
    () => modelos.filter((m) => m.marcaId === s.marcaId),
    [modelos, s.marcaId],
  );

  const modeloAtual = modelos.find((m) => m.id === s.modeloId);
  const bastidores = modeloAtual?.bastidores ?? [];

  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Máquina</p>
        <h1 className="text-2xl">Qual máquina você usa?</h1>
      </div>

      {modeloSalvo && marcaSalva && !trocar ? (
        <div className="space-y-3">
          <RadioCard
            emoji="🧵"
            title={`${marcaSalva.nome} ${modeloSalvo.nome}`}
            description={`Formato ${s.formato} · sua máquina salva`}
            selected={usandoSalva}
            onSelect={() =>
              s.set({
                modeloId: modeloSalvo.id,
                marcaId: modeloSalvo.marcaId,
                escolherPeloFormato: false,
                formato: (modeloSalvo.formatos[0] as Formato) ?? s.formato,
              })
            }
          />
          <button
            className="text-sm font-semibold text-red underline"
            onClick={() => {
              setTrocar(true);
              s.set({ modeloId: null });
            }}
          >
            Trocar máquina
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          <Field label="Marca" htmlFor="marca">
            <Select
              id="marca"
              value={s.marcaId ?? ""}
              onChange={(e) =>
                s.set({ marcaId: e.target.value || null, modeloId: null })
              }
            >
              <option value="">Selecione a marca</option>
              {marcas.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.nome}
                </option>
              ))}
            </Select>
          </Field>

          {s.marcaId && !s.escolherPeloFormato && (
            <Field label="Modelo" htmlFor="modelo">
              <Select
                id="modelo"
                value={s.modeloId ?? ""}
                onChange={(e) => {
                  const mod = modelos.find((m) => m.id === e.target.value);
                  s.set({
                    modeloId: e.target.value || null,
                    formato: (mod?.formatos[0] as Formato) ?? s.formato,
                    bastidorRotulo: null,
                  });
                }}
              >
                <option value="">Selecione o modelo</option>
                {modelosDaMarca.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.nome}
                  </option>
                ))}
              </Select>
            </Field>
          )}

          {s.marcaId && !s.escolherPeloFormato && (
            <button
              className="text-sm font-semibold text-red underline"
              onClick={() => s.set({ escolherPeloFormato: true, modeloId: null })}
            >
              Não achei minha máquina na lista
            </button>
          )}

          {s.escolherPeloFormato && (
            <Field
              label="Qual formato a sua máquina aceita?"
              hint="Se não souber, veja no manual da sua máquina."
            >
              <div className="space-y-2">
                {formatosDisponiveis.map((f) => (
                  <RadioCard
                    key={f.id}
                    title={f.id}
                    description={f.rotulo}
                    selected={s.formato === f.id}
                    onSelect={() => s.set({ formato: f.id })}
                  />
                ))}
              </div>
            </Field>
          )}
        </div>
      )}

      {bastidores.length > 0 && (
        <Field label="Qual bastidor você vai usar?">
          <div className="space-y-2">
            {bastidores.map((b) => {
              const cabe = s.larguraCm <= b.largura && s.alturaCm <= b.altura;
              return (
                <div key={b.rotulo}>
                  <RadioCard
                    title={b.rotulo}
                    description={
                      cabe ? undefined : "Neste tamanho, o bordado não cabe neste bastidor."
                    }
                    selected={s.bastidorRotulo === b.rotulo}
                    onSelect={() => s.set({ bastidorRotulo: b.rotulo })}
                  />
                  {!cabe && s.bastidorRotulo === b.rotulo && (
                    <div className="mt-2 flex items-start gap-2 rounded-xl border border-terracota-soft bg-terracota-soft/40 p-3 text-sm">
                      <IconWarning className="mt-0.5 text-red" />
                      <div className="space-y-2">
                        <p>Use um bastidor maior ou diminua o tamanho do bordado.</p>
                        <Button
                          size="md"
                          variant="secondary"
                          onClick={() => {
                            const escala = Math.min(
                              b.largura / s.larguraCm,
                              b.altura / s.alturaCm,
                            );
                            s.set({
                              larguraCm:
                                Math.round(s.larguraCm * escala * 10) / 10,
                              alturaCm:
                                Math.round(s.alturaCm * escala * 10) / 10,
                            });
                          }}
                        >
                          Reduzir automaticamente
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </Field>
      )}
    </div>
  );
}

export function maquinaCompleta(): boolean {
  const s = useWizard.getState();
  if (s.escolherPeloFormato) return !!s.formato;
  return !!s.modeloId;
}
