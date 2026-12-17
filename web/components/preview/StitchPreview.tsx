"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";

/**
 * Previa ILUSTRATIVA da matriz (Fase 1 nao tem motor real).
 * Desenha "pontos" em SVG a partir de uma semente deterministica e
 * permite ver a simulacao (desenho progressivo na sequencia aproximada).
 */

function semente(str: string): () => number {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return () => {
    h += 0x6d2b79f5;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const PALETA = ["#B5654A", "#8A9A7B", "#3A2E2A", "#C99A6B", "#6F7F62"];

export function StitchPreview({
  seed,
  cores,
  className,
}: {
  seed: string;
  cores: number;
  className?: string;
}) {
  const rand = useRef(semente(seed));
  const [segmentos] = useState(() => {
    const r = rand.current;
    const totalCores = Math.max(1, Math.min(cores || 1, PALETA.length));
    const linhas: { d: string; cor: string }[] = [];
    for (let c = 0; c < totalCores; c++) {
      const cor = PALETA[c];
      const nLinhas = 6 + Math.floor(r() * 8);
      for (let i = 0; i < nLinhas; i++) {
        const y = 20 + r() * 160;
        const x0 = 20 + r() * 60;
        const x1 = 120 + r() * 160;
        const wobble = 4 + r() * 8;
        linhas.push({
          cor,
          d: `M ${x0} ${y} C ${x0 + 40} ${y - wobble}, ${x1 - 40} ${y + wobble}, ${x1} ${y}`,
        });
      }
    }
    return linhas;
  });

  const [animando, setAnimando] = useState(false);
  const [visiveis, setVisiveis] = useState(segmentos.length);

  useEffect(() => {
    if (!animando) return;
    setVisiveis(0);
    let i = 0;
    const timer = setInterval(() => {
      i += 1;
      setVisiveis(i);
      if (i >= segmentos.length) {
        clearInterval(timer);
        setAnimando(false);
      }
    }, 90);
    return () => clearInterval(timer);
  }, [animando, segmentos.length]);

  return (
    <div className={cn("space-y-3", className)}>
      <div className="overflow-hidden rounded-2xl border border-line bg-white">
        <svg viewBox="0 0 300 200" className="h-auto w-full" role="img"
          aria-label="Previa ilustrativa do bordado">
          <rect x="0" y="0" width="300" height="200" fill="#FBF7F1" />
          {segmentos.slice(0, visiveis).map((s, i) => (
            <path
              key={i}
              d={s.d}
              stroke={s.cor}
              strokeWidth="2.4"
              strokeLinecap="round"
              strokeDasharray="0.1 5"
              fill="none"
            />
          ))}
        </svg>
      </div>
      <Button
        variant="secondary"
        size="md"
        onClick={() => setAnimando(true)}
        disabled={animando}
      >
        {animando ? "Desenhando…" : "▶ Ver simulacao"}
      </Button>
      <p className="text-xs text-ink-muted">
        Imagem ilustrativa. A previa real dos pontos entra nas proximas fases do
        desenvolvimento.
      </p>
    </div>
  );
}
