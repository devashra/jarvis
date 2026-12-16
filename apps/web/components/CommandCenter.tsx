'use client';

import {Activity, Bot, Mic, MicOff, Send, Square} from 'lucide-react';
import {motion} from 'motion/react';
import dynamic from 'next/dynamic';
import {useEffect, useRef, useState} from 'react';
import {API_URL, AgentEvent, getHealth, runCommand} from '@/lib/api';
import {speak, startMicLevel} from '@/lib/audio';
import MetricsPanel from './MetricsPanel';
import VoiceWave from './VoiceWave';

const HoloCore = dynamic(() => import('./HoloCore'), {ssr: false});

export default function CommandCenter() {
  const [online, setOnline] = useState<boolean | null>(null);
  const [agents, setAgents] = useState<string[]>([]);
  const [log, setLog] = useState<string[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [level, setLevel] = useState(0);
  const [bins, setBins] = useState<Uint8Array | null>(null);
  const stopMic = useRef<(() => void) | null>(null);

  useEffect(() => {
    getHealth().then((h) => {
      setOnline(!!h);
      if (h) setAgents(h.agents);
    });
    let es: EventSource | null = null;
    try {
      es = new EventSource(`${API_URL}/events`);
      es.onmessage = (m) => {
        const ev = JSON.parse(m.data) as AgentEvent;
        setLog((l) => [`${ev.type}: ${ev.message ?? ev.review ?? ev.request ?? ''}`, ...l].slice(0, 30));
      };
    } catch {
      /* API offline */
    }
    return () => es?.close();
  }, []);

  async function toggleMic() {
    if (stopMic.current) {
      stopMic.current();
      stopMic.current = null;
      setLevel(0);
      setBins(null);
      return;
    }
    try {
      stopMic.current = await startMicLevel((l, b) => {
        setLevel(l);
        setBins(new Uint8Array(b));
      });
    } catch {
      setLog((l) => ['microfone: permissão negada ou indisponível', ...l]);
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    setBusy(true);
    setLog((l) => [`você: ${input}`, ...l]);
    try {
      const r = await runCommand(input);
      setLog((l) => [`jarvis: ${r.review}`, ...l]);
      speak(`Concluído. ${r.review}`);
    } catch (err) {
      setLog((l) => [`erro: ${(err as Error).message}`, ...l]);
    } finally {
      setBusy(false);
      setInput('');
    }
  }

  return (
    <main className="mx-auto grid max-w-7xl gap-4 p-4 pb-[max(1rem,env(safe-area-inset-bottom))] lg:grid-cols-[1fr_1.2fr_1fr]">
      <section className="hud-panel p-4" aria-labelledby="agents-title">
        <h2 id="agents-title" className="hud-title flex items-center gap-2"><Bot size={14} /> Agentes</h2>
        <p className="mt-2 text-xs" data-testid="api-status">
          API: {online === null ? 'verificando…' : online ? 'online' : 'offline'}
        </p>
        <ul className="mt-3 space-y-2">
          {(agents.length ? agents : ['researcher', 'scriptwriter', 'video_producer', 'analyst']).map((a, i) => (
            <motion.li key={a} initial={{opacity: 0, x: -12}} animate={{opacity: 1, x: 0}} transition={{delay: i * 0.08}}
              className="flex items-center justify-between rounded-lg border border-cyan-400/20 px-3 py-2 text-sm">
              <span>{a}</span>
              <span className={`h-2 w-2 rounded-full ${online ? 'bg-emerald-400' : 'bg-slate-500'}`} aria-hidden />
            </motion.li>
          ))}
        </ul>
      </section>

      <section className="flex flex-col items-center gap-3">
        <HoloCore level={level} />
        <VoiceWave bins={bins} />
        <form onSubmit={submit} className="hud-panel flex w-full items-center gap-2 p-2">
          <button type="button" onClick={toggleMic} aria-label={stopMic.current ? 'Desligar microfone' : 'Ligar microfone'}
            className="rounded-lg p-2 hover:bg-cyan-400/10">
            {stopMic.current ? <MicOff size={18} /> : <Mic size={18} />}
          </button>
          <label htmlFor="cmd" className="sr-only">Comando</label>
          <input id="cmd" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Dê um comando ao JARVIS…"
            className="min-w-0 flex-1 bg-transparent px-2 py-2 text-sm outline-none placeholder:text-cyan-200/40" />
          <button type="button" onClick={() => window.speechSynthesis?.cancel()} aria-label="Interromper fala"
            className="rounded-lg p-2 hover:bg-cyan-400/10"><Square size={16} /></button>
          <button type="submit" disabled={busy} aria-label="Enviar comando"
            className="rounded-lg bg-cyan-400/20 p-2 hover:bg-cyan-400/30 disabled:opacity-40"><Send size={16} /></button>
        </form>
      </section>

      <div className="flex flex-col gap-4">
        <MetricsPanel />
        <section className="hud-panel min-h-48 p-4" aria-labelledby="log-title">
          <h2 id="log-title" className="hud-title flex items-center gap-2"><Activity size={14} /> Monitor de tarefas</h2>
          <ol className="mt-2 max-h-64 space-y-1 overflow-auto font-mono text-xs text-cyan-100/80" aria-live="polite">
            {log.length ? log.map((l, i) => <li key={i}>{l}</li>) : <li>Aguardando comandos.</li>}
          </ol>
        </section>
      </div>
    </main>
  );
}
