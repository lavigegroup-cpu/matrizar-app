/**
 * Consome o HINT `?t=` da página de obrigado e grava (se aplicável) o cookie
 * httpOnly `mtz_thx` — SERVER ONLY.
 *
 * Por que um Route Handler: `cookies().set()` não pode rodar no render de uma
 * page (Next lança "Cookies can only be modified in a Server Action or Route
 * Handler"). A page apenas delega para cá quando chega com `?t=` e sem cookie.
 *
 * `?t=` continua sendo só HINT de lookup — o gate real é a compra APROVADA
 * persistida pelo webhook (`mintThankYouSessionFromHint`). Hint inválido / erro
 * -> nenhum cookie, redireciona para `/obrigado` (estado seguro). Sempre 2XX/3XX,
 * nunca 500. A URL final é `/obrigado` sem query (não deixa id/token exposto).
 */
import { NextResponse, type NextRequest } from "next/server";
import { mintThankYouSessionFromHint } from "@/lib/commerce/thank-you";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const COOKIE = "mtz_thx";
const TTL_SECONDS = 60 * 45;

export async function GET(req: NextRequest) {
  const hint = req.nextUrl.searchParams.get("t");
  const res = NextResponse.redirect(new URL("/obrigado", req.nextUrl.origin));

  if (hint) {
    try {
      const minted = await mintThankYouSessionFromHint(hint);
      if (minted && "token" in minted && minted.token) {
        res.cookies.set(COOKIE, minted.token, {
          httpOnly: true,
          secure: process.env.NODE_ENV === "production",
          sameSite: "lax",
          path: "/",
          maxAge: TTL_SECONDS,
        });
      }
    } catch {
      // lookup falhou / hint inválido -> estado seguro, sem cookie
    }
  }

  return res;
}
