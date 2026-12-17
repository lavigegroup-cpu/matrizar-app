/**
 * Ilustração leve de "linha → ponto sobre o bastidor" — mesma linguagem da marca.
 * Substitui o AssetPlaceholder nas telas principais de acesso (Fase 1).
 * Não é uma biblioteca de assets — é 1 SVG inline, barato, on-brand.
 */
export function StitchArt({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 360 220"
      className={className ?? "h-auto w-full max-w-[360px]"}
      role="img"
      aria-label="Da linha ao ponto, no bastidor"
    >
      {/* bastidor */}
      <ellipse
        cx="180"
        cy="120"
        rx="120"
        ry="78"
        fill="none"
        stroke="#E4DBCB"
        strokeWidth="10"
      />
      <ellipse cx="180" cy="120" rx="108" ry="66" fill="#FFFFFF" />
      {/* linha que vira ponto */}
      <path
        d="M92 150 q54 -44 108 -18 q58 24 84 -52"
        fill="none"
        stroke="#CE1A1A"
        strokeWidth="4"
        strokeLinecap="round"
        strokeDasharray="0.5 13"
      />
      <circle cx="284" cy="80" r="6" fill="#CE1A1A" />
      <circle cx="284" cy="104" r="6" fill="#CE1A1A" />
      <circle cx="284" cy="128" r="6" fill="#1E1A17" />
      {/* agulha */}
      <path
        d="M60 176 L96 140"
        stroke="#1E1A17"
        strokeWidth="4"
        strokeLinecap="round"
      />
      <circle cx="60" cy="176" r="3.4" fill="none" stroke="#1E1A17" strokeWidth="3" />
    </svg>
  );
}
