'use client';

import {useEffect, useRef} from 'react';

/** Visualização de ondas sonoras (barras) a partir do espectro do microfone. */
export default function VoiceWave({bins}: {bins: Uint8Array | null}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = canvas.current;
    const ctx = c?.getContext('2d');
    if (!c || !ctx) return;
    const w = (c.width = c.clientWidth * devicePixelRatio);
    const h = (c.height = c.clientHeight * devicePixelRatio);
    ctx.clearRect(0, 0, w, h);
    const n = 48;
    for (let i = 0; i < n; i++) {
      const v = bins ? bins[Math.floor((i / n) * bins.length * 0.7)] / 255 : 0.04 + 0.03 * Math.sin(i);
      const bh = Math.max(2, v * h * 0.9);
      ctx.fillStyle = `rgba(56,225,255,${0.35 + v * 0.65})`;
      ctx.fillRect((i / n) * w + 2, (h - bh) / 2, w / n - 4, bh);
    }
  }, [bins]);
  return <canvas ref={canvas} className="h-16 w-full" aria-label="Ondas sonoras" role="img" />;
}
