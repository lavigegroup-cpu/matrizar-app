/**
 * Decisão de estado da página /obrigado — função PURA, sem I/O, para poder ser
 * testada isoladamente (Casos A–D). A page apenas coleta os dois sinais
 * (sessão de checkout via cookie `mtz_thx` + fallback read-only de usuário
 * logado com entitlement ACTIVE) e mapeia o resultado para o JSX.
 *
 * Regra central:
 *  - entitlement ACTIVE (por cookie OU por login) => acesso liberado;
 *  - cookie presente mas ainda não ACTIVE => "provisionando" (aí sim faz
 *    sentido um "Verificar acesso", porque um refresh pode mudar o estado);
 *  - sem cookie e sem login => NÃO afirmar que está esperando o entitlement:
 *    manda o cliente criar a senha pelo link seguro (posse do e-mail provada
 *    pelo Supabase Auth, nunca pela querystring).
 */

export type ObrigadoView =
  | "liberado_novo" // ACTIVE + primeiro acesso -> "Criar minha senha e entrar"
  | "liberado_entrar" // ACTIVE + conta já usável (existente ou logada) -> "Entrar na Matrizar"
  | "provisionando" // sessão de checkout identificável, entitlement ainda não ACTIVE
  | "primeiro_acesso"; // sem sessão identificável -> criar senha pelo e-mail da compra

export interface ObrigadoSignals {
  /** Resultado de resolveAccessSession(cookie mtz_thx); null se não há cookie/sessão. */
  sess: { entitlementActive: boolean; isNewUser: boolean } | null;
  /** Usuário Supabase autenticado E has_active_entitlement(user, 'matrizar'). Só leitura. */
  loggedInActive: boolean;
}

/** Título (h1) de cada estado — fonte única, usada pela page e pelos testes. */
export const TITULO_OBRIGADO: Record<ObrigadoView, string> = {
  liberado_novo: "Seu acesso está liberado!",
  liberado_entrar: "Seu acesso está liberado!",
  provisionando: "Estamos liberando seu acesso",
  // sem contexto de compra: NÃO afirmamos "Pagamento confirmado!".
  primeiro_acesso: "Finalize seu acesso",
};

export function decideObrigadoView({ sess, loggedInActive }: ObrigadoSignals): ObrigadoView {
  if (sess?.entitlementActive) {
    return sess.isNewUser ? "liberado_novo" : "liberado_entrar";
  }
  if (loggedInActive) return "liberado_entrar";
  if (sess) return "provisionando";
  return "primeiro_acesso";
}
