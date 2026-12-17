"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

type Ev = {
  t: string;
  s: number;
  e: number;
  f?: [number, number];
  p?: [number, number];
  o?: number;
  c?: number;
  l?: string;
};
type Timeline = {
  total_seconds: number;
  bounds_mm: [number, number, number, number];
  event_count: number;
  events: Ev[];
};

const FALLBACK = "#8a8a8a";

export function SimulacaoPlayer({
  timelineUrl,
  widthMm,
  heightMm,
  paletteHex,
}: {
  timelineUrl: string;
  widthMm: number;
  heightMm: number;
  paletteHex: string[];
}) {
  const [tl, setTl] = useState<Timeline | null>(null);
  const [erro, setErro] = useState(false);
  const [aberto, setAberto] = useState(false);
  const [tocando, setTocando] = useState(false);
  const [prog, setProg] = useState(0); // 0..1
  const [vel, setVel] = useState(2);
  const [mostrarUnderlay, setMostrarUnderlay] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const rafRef = useRef<number | null>(null);
  const ultimoTsRef = useRef<number>(0);

  useEffect(() => {
    if (!aberto || tl || erro) return;
    fetch(timelineUrl)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("falha"))))
      .then((j: Timeline) => setTl(j))
      .catch(() => setErro(true));
  }, [aberto, timelineUrl, tl, erro]);

  const cor = useCallback(
    (id: number | undefined) =>
      id != null && paletteHex[id] ? paletteHex[id] : FALLBACK,
    [paletteHex],
  );

  const desenhar = useCallback(
    (frac: number) => {
      const cv = canvasRef.current;
      if (!cv || !tl) return;
      const ctx = cv.getContext("2d");
      if (!ctx) return;
      const W = cv.width;
      const H = cv.height;
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = "#faf8f4";
      ctx.fillRect(0, 0, W, H);

      const lado = Math.max(widthMm, heightMm, 1e-6);
      const m = 12;
      const s = (Math.min(W, H) - 2 * m) / lado;
      const ox = (W - widthMm * s) / 2;
      const oy = (H - heightMm * s) / 2;
      const X = (x: number) => ox + x * s;
      const Y = (y: number) => oy + y * s;

      const alvo = frac * tl.total_seconds;
      ctx.lineCap = "round";
      let prev: [number, number] | null = null;
      let prevKey = "";
      let feitos = 0;
      for (const ev of tl.events) {
        if (ev.s > alvo) break;
        if (ev.t === "STITCH" && ev.p) {
          const isUnder = ev.l === "underlay";
          if (isUnder && !mostrarUnderlay) {
            prev = ev.p;
            continue;
          }
          const key = `${ev.o}-${ev.l}-${ev.c}`;
          ctx.strokeStyle = cor(ev.c);
          ctx.globalAlpha = isUnder ? 0.4 : 0.95;
          ctx.lineWidth = isUnder ? 1 : 2;
          if (prev && prevKey === key) {
            ctx.beginPath();
            ctx.moveTo(X(prev[0]), Y(prev[1]));
            ctx.lineTo(X(ev.p[0]), Y(ev.p[1]));
            ctx.stroke();
          }
          prev = ev.p;
          prevKey = key;
          feitos++;
        } else if (
          ev.t === "JUMP" ||
          ev.t === "TRIM" ||
          ev.t === "COLOR_CHANGE" ||
          ev.t === "STOP"
        ) {
          if (ev.p) prev = ev.p;
          prevKey = "";
        }
      }
      ctx.globalAlpha = 1;
      // agulha
      if (prev) {
        ctx.fillStyle = "#c0392b";
        ctx.beginPath();
        ctx.arc(X(prev[0]), Y(prev[1]), 3.5, 0, Math.PI * 2);
        ctx.fill();
      }
      return feitos;
    },
    [tl, widthMm, heightMm, cor, mostrarUnderlay],
  );

  useEffect(() => {
    desenhar(prog);
  }, [prog, desenhar]);

  useEffect(() => {
    if (!tocando || !tl) return;
    const passo = (ts: number) => {
      if (!ultimoTsRef.current) ultimoTsRef.current = ts;
      const dt = (ts - ultimoTsRef.current) / 1000;
      ultimoTsRef.current = ts;
      setProg((p) => {
        const np = p + (dt * vel) / Math.max(1, tl.total_seconds);
        if (np >= 1) {
          setTocando(false);
          return 1;
        }
        return np;
      });
      rafRef.current = requestAnimationFrame(passo);
    };
    rafRef.current = requestAnimationFrame(passo);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      ultimoTsRef.current = 0;
    };
  }, [tocando, tl, vel]);

  const pontosFeitos = useMemo(() => {
    if (!tl) return 0;
    const alvo = prog * tl.total_seconds;
    let n = 0;
    for (const ev of tl.events) {
      if (ev.s > alvo) break;
      if (ev.t === "STITCH") n++;
    }
    return n;
  }, [tl, prog]);

  if (!aberto) {
    return (
      <button
        type="button"
        onClick={() => setAberto(true)}
        className="inline-flex items-center gap-2 rounded-btn border border-line bg-card px-4 py-2.5 font-display text-sm font-bold text-ink hover:bg-sand"
      >
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-red text-white">
          <svg viewBox="0 0 24 24" className="h-3 w-3" fill="currentColor" aria-hidden>
            <path d="M8 5.5v13a1 1 0 0 0 1.5.87l11-6.5a1 1 0 0 0 0-1.74l-11-6.5A1 1 0 0 0 8 5.5z" />
          </svg>
        </span>
        Ver simulação do bordado
      </button>
    );
  }

  return (
    <div className="space-y-3 rounded-2xl border border-line bg-sand p-3 sm:p-4">
      {erro ? (
        <p className="p-4 text-sm text-red-dark">
          Não foi possível carregar a simulação.
        </p>
      ) : !tl ? (
        <p className="p-4 text-sm text-ink-muted">Carregando simulação…</p>
      ) : (
        <>
          <canvas
            ref={canvasRef}
            width={560}
            height={Math.round((560 * heightMm) / Math.max(widthMm, 1))}
            className="mx-auto w-full max-w-[560px] rounded-card border border-line bg-card"
          />
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label={tocando ? "Pausar" : "Reproduzir"}
              onClick={() => {
                if (prog >= 1) setProg(0);
                setTocando((v) => !v);
              }}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-red text-white shadow-primary"
            >
              {tocando ? (
                <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden>
                  <rect x="6" y="5" width="4" height="14" rx="1" />
                  <rect x="14" y="5" width="4" height="14" rx="1" />
                </svg>
              ) : (
                <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden>
                  <path d="M8 5.5v13a1 1 0 0 0 1.5.87l11-6.5a1 1 0 0 0 0-1.74l-11-6.5A1 1 0 0 0 8 5.5z" />
                </svg>
              )}
            </button>
            <input
              type="range"
              min={0}
              max={1000}
              value={Math.round(prog * 1000)}
              aria-label="Progresso da simulação"
              onChange={(e) => {
                setTocando(false);
                setProg(Number(e.target.value) / 1000);
              }}
              className="h-2 flex-1 accent-red"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex gap-1.5">
              {[1, 2, 5, 10].map((v) => (
                <button
                  key={v}
                  onClick={() => setVel(v)}
                  className={
                    "rounded-pill border px-3 py-1 text-xs font-bold " +
                    (vel === v
                      ? "border-red bg-red text-white"
                      : "border-line bg-card text-ink-muted")
                  }
                >
                  {v}×
                </button>
              ))}
            </div>
            <span className="text-xs text-ink-muted">
              {Math.round(prog * 100)}% · {pontosFeitos} pontos
            </span>
          </div>
        </>
      )}
    </div>
  );
}
