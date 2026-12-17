import crypto from "node:crypto";

export const sha256Hex = (s: string): string =>
  crypto.createHash("sha256").update(s).digest("hex");

/** token opaco para a sessão da página de obrigado (só o hash vai ao banco). */
export function newOpaqueToken(): { token: string; hash: string } {
  const token = crypto.randomBytes(32).toString("base64url");
  return { token, hash: sha256Hex(token) };
}

export const payloadHash = (raw: string): string => sha256Hex(raw);
