import type { Config } from "tailwindcss";

/**
 * Matrizar Design System v1. Valores extraídos de matrizar.vercel.app.
 * Ver docs/design-system.md e lib/design-tokens.ts.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#F7F3EC",
        sand: "#F0E9DD",
        card: "#FFFFFF",
        surface: "#FFFFFF", // alias legado
        cream: "#F7F3EC", // alias legado
        line: "#E4DBCB",

        ink: {
          DEFAULT: "#1E1A17",
          muted: "#5C534A",
        },
        body: "#403A34",
        muted: "#5C534A",

        // Acento primário da marca (era "terracota" no legado — mesmo papel).
        red: {
          DEFAULT: "#CE1A1A",
          dark: "#A11313",
          tint: "#FBE9E7",
        },
        terracota: {
          // aliases legados → apontam para o vermelho da marca
          DEFAULT: "#CE1A1A",
          dark: "#A11313",
          soft: "#FBE9E7",
        },

        ok: {
          DEFAULT: "#2E7D32",
          bg: "#EAF3EA",
          border: "#CBE3CB",
          text: "#2C5A31",
        },
        success: "#2E7D32", // alias legado

        wa: {
          DEFAULT: "#25D366",
          dark: "#1EBE5A",
        },

        // Cores funcionais por etapa (secundárias — ícone/badge/borda/faixa/fundo suave).
        step: {
          "arte-tint": "#F6E7DF",
          "arte-solid": "#B5654A",
          "arte-text": "#7A3F2C",
          "tecido-tint": "#E7EDDF",
          "tecido-solid": "#7C8C6B",
          "tecido-text": "#455138",
          "tamanho-tint": "#F3E7CC",
          "tamanho-solid": "#C6A15B",
          "tamanho-text": "#6E5626",
          "maquina-tint": "#DDE9E7",
          "maquina-solid": "#2B6464",
          "maquina-text": "#1D4443",
          "estilo-tint": "#F4E2DA",
          "estilo-solid": "#C27C63",
          "estilo-text": "#7A3F2C",
          "previa-tint": "#F0E1DE",
          "previa-solid": "#8A2E2E",
          "previa-text": "#5B1A17",
        },

        // aliases legados de "sage" → tecido
        sage: {
          DEFAULT: "#7C8C6B",
          dark: "#455138",
          soft: "#E7EDDF",
        },
      },
      fontFamily: {
        display: ["var(--font-display)", "Plus Jakarta Sans", "system-ui", "sans-serif"],
        sans: ["var(--font-text)", "Inter", "system-ui", "sans-serif"],
        serif: ["var(--font-text)", "Inter", "system-ui", "sans-serif"], // sem serifada
      },
      borderRadius: {
        tag: "8px",
        field: "12px",
        btn: "14px",
        xl: "14px", // alias legado
        card: "16px",
        "2xl": "18px", // alias legado
        cardlg: "18px",
      },
      boxShadow: {
        card: "0 1px 3px rgba(30,26,23,.06), 0 8px 24px rgba(30,26,23,.05)",
        primary: "0 6px 18px rgba(206,26,26,.28)",
        feature: "0 14px 40px rgba(206,26,26,.16)",
        modal: "0 24px 60px rgba(30,26,23,.35)",
        lift: "0 12px 30px rgba(30,26,23,.10)",
      },
      spacing: {
        18: "4.5rem",
      },
      maxWidth: {
        reading: "40rem",
      },
    },
  },
  plugins: [],
};

export default config;
