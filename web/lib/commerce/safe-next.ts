/** allowlist estrita de destinos pós-login — nunca permite open redirect. */
const NEXT_ALLOW = new Set(["/criar-senha", "/onboarding", "/dashboard"]);

export function safeNext(n: string | null | undefined): string {
  if (!n) return "/criar-senha";
  if (!n.startsWith("/") || n.startsWith("//") || n.startsWith("/\\")) {
    return "/criar-senha";
  }
  const clean = n.split("?")[0].split("#")[0];
  return NEXT_ALLOW.has(clean) ? clean : "/criar-senha";
}
