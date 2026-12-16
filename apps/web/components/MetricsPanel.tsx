'use client';

import {Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis} from 'recharts';

// Dados DEMONSTRATIVOS (sintéticos) — substituídos pelos relatórios reais quando as integrações forem autorizadas.
const demo = Array.from({length: 14}, (_, i) => ({dia: `D${i + 1}`, views: Math.round(8000 + 4000 * Math.sin(i / 2) + i * 900)}));

export default function MetricsPanel() {
  return (
    <section className="hud-panel p-4" aria-labelledby="metrics-title">
      <div className="flex items-center justify-between">
        <h2 id="metrics-title" className="hud-title">Métricas de redes sociais</h2>
        <span className="rounded bg-amber-400/15 px-2 py-0.5 text-[10px] text-amber-300">DADOS DE DEMONSTRAÇÃO</span>
      </div>
      <div className="mt-3 h-40">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={demo}>
            <defs>
              <linearGradient id="g" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0" stopColor="#38e1ff" stopOpacity={0.6} />
                <stop offset="1" stopColor="#38e1ff" stopOpacity={0} />
              </linearGradient>
            </defs>
            <XAxis dataKey="dia" stroke="#4b6b7a" fontSize={10} />
            <YAxis stroke="#4b6b7a" fontSize={10} width={40} />
            <Tooltip contentStyle={{background: '#06121f', border: '1px solid #164e63'}} />
            <Area type="monotone" dataKey="views" stroke="#38e1ff" fill="url(#g)" isAnimationActive={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
