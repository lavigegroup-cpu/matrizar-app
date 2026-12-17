"use client";

import { useEffect } from "react";
import { useWizard } from "@/store/wizard";

/**
 * Reseta o rascunho do wizard depois de um sucesso CONFIRMADO — só é montado
 * quando a página abre com `?nova=1` (ou seja, `gerarMatriz` terminou e o
 * servidor redirecionou para cá). Assim o próximo `/nova-matriz` começa limpo,
 * sem depender de timeout e sem apagar estado durante tentativa/erro.
 */
export function LimparWizard() {
  useEffect(() => {
    useWizard.getState().limpar();
  }, []);
  return null;
}
