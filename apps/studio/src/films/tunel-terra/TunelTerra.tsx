import {useMemo} from 'react';
import * as THREE from 'three';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {loadFont} from '@remotion/google-fonts/Montserrat';
import {z} from 'zod';
import track from '../../../public/tt/track.json';
import wordsPt from '../../../public/tt/words_pt.json';
import wordsEn from '../../../public/tt/words_en.json';
import {Sparks} from './Sparks';

const {fontFamily} = loadFont('normal', {weights: ['700', '900'], subsets: ['latin', 'latin-ext']});

export const tunelSchema = z.object({lang: z.enum(['pt', 'en'])});
export const TT_FRAMES = 150;

const CYAN = '#4fe3ff';
const GOLD = '#ffd23f';
const FALL0 = track.fallStart / 30;
const FALL1 = track.fallEnd / 30;

const COPY = {
  pt: {you: 'VOCÊ', label: 'TEMPO DE QUEDA', unit: 'min'},
  en: {you: 'YOU', label: 'FALL TIME', unit: 'min'},
};

type Word = {text: string; start: number; end: number};
type Chunk = {words: Word[]; start: number; end: number};

/** Legendas em blocos curtos (até 3 palavras, quebra na pontuação), como no vídeo de referência. */
function chunk(words: Word[]): Chunk[] {
  const out: Chunk[] = [];
  let cur: Word[] = [];
  // palavras curtas de ligação nunca fecham um bloco: vão junto com a palavra seguinte
  const glue = /^(a|e|o|em|num|de|do|da|que|the|a|and|in|into|you'd|through|other)$/i;
  words.forEach((w, i) => {
    cur.push(w);
    const next = words[i + 1];
    const punct = /[,.:!?]$/.test(w.text);
    const nextIsNumber = next && /^\d/.test(next.text);
    const isNumber = /^\d/.test(w.text);
    const endHere = !next || punct || (cur.length >= 3 && !glue.test(w.text)) || (nextIsNumber && !isNumber && !glue.test(w.text));
    if (endHere) {
      out.push({words: cur, start: cur[0].start - 0.05, end: 0});
      cur = [];
    }
  });
  out.forEach((c, i) => {
    const last = c.words[c.words.length - 1];
    c.end = out[i + 1] ? out[i + 1].start : Math.max(last.end + 0.6, 5);
  });
  return out;
}

const Captions: React.FC<{t: number; frame: number; words: Word[]}> = ({t, frame, words}) => {
  const {fps} = useVideoConfig();
  const chunks = useMemo(() => chunk(words), [words]);
  const c = chunks.find((k) => t >= k.start && t < k.end);
  if (!c) return null;
  const local = frame - Math.round(c.start * fps);
  const pop = spring({frame: local, fps, config: {damping: 11, stiffness: 220, mass: 0.6}});
  const isPunch = c.words.some((w) => /^\d/.test(w.text));
  return (
    <div
      style={{
        position: 'absolute',
        top: isPunch ? 1095 : 1130,
        width: '100%',
        display: 'flex',
        justifyContent: 'center',
        flexWrap: 'wrap',
        gap: '0 22px',
        padding: '0 70px',
        boxSizing: 'border-box',
        transform: `scale(${0.72 + 0.28 * pop}) translateY(${(1 - pop) * 26}px)`,
        opacity: Math.min(1, pop * 1.6),
      }}
    >
      {c.words.map((w, i) => {
        const hot = /^\d/.test(w.text) || (isPunch && i > 0);
        const spoken = t >= w.start - 0.03;
        return (
          <span
            key={i}
            style={{
              fontFamily,
              fontWeight: 900,
              fontSize: isPunch ? 112 : c.words.map((x) => x.text).join(' ').length > 17 ? 72 : 84,
              letterSpacing: -1,
              color: hot ? GOLD : '#ffffff',
              opacity: spoken ? 1 : 0.92,
              WebkitTextStroke: '14px #000',
              paintOrder: 'stroke fill',
              textShadow: hot
                ? '0 0 34px rgba(255,190,40,0.75), 0 8px 0 rgba(0,0,0,0.55)'
                : '0 8px 0 rgba(0,0,0,0.5), 0 0 30px rgba(0,0,0,0.6)',
              lineHeight: 1.08,
            }}
          >
            {w.text.replace(/[,.]$/, '')}
          </span>
        );
      })}
    </div>
  );
};

/** Rótulo "VOCÊ" com seta que segue a bolinha (posição exportada pelo Blender). */
const YouTag: React.FC<{frame: number; text: string}> = ({frame, text}) => {
  const {fps} = useVideoConfig();
  const p = track.frames[Math.min(frame, track.frames.length - 1)];
  const inn = spring({frame: frame - 3, fps, config: {damping: 12, stiffness: 180}});
  const out = interpolate(frame, [30, 38], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const o = inn * out;
  if (o <= 0.001) return null;
  const x = p.x * 1080;
  const y = p.y * 1920;
  return (
    <div style={{position: 'absolute', left: x - 200, top: y - 250, width: 400, height: 200, opacity: o}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 20 + (1 - inn) * 30,
          margin: '0 auto',
          width: 'fit-content',
          padding: '10px 30px',
          borderRadius: 999,
          background: 'rgba(5,20,30,0.72)',
          border: `4px solid ${CYAN}`,
          boxShadow: `0 0 30px ${CYAN}88`,
          fontFamily,
          fontWeight: 900,
          fontSize: 54,
          color: '#fff',
          letterSpacing: 3,
          transform: `scale(${0.6 + 0.4 * inn})`,
        }}
      >
        {text}
      </div>
      <svg width={400} height={200} style={{position: 'absolute', left: 0, top: 0}}>
        <path d="M200 118 L200 178 M184 162 L200 180 L216 162" stroke={CYAN} strokeWidth={8} strokeLinecap="round" fill="none" />
      </svg>
    </div>
  );
};

/** Contador do tempo de queda (mm:ss) sobre o mostrador renderizado no Manim. */
const Counter: React.FC<{frame: number; t: number; lang: 'pt' | 'en'}> = ({frame, t, lang}) => {
  const {fps} = useVideoConfig();
  const k = COPY[lang];
  const appear = spring({frame: frame - Math.round(FALL0 * fps) + 4, fps, config: {damping: 13, stiffness: 160}});
  const p = interpolate(t, [FALL0, FALL1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const secs = p * (38 * 60 + 11); // 38 min 11 s (Klotz, 2015)
  const mm = Math.floor(secs / 60);
  const ss = Math.floor(secs % 60);
  const done = t >= FALL1;
  const punch = spring({frame: frame - Math.round(FALL1 * fps), fps, config: {damping: 8, stiffness: 260, mass: 0.7}});
  const scale = (0.5 + 0.5 * appear) * (done ? 1 + 0.22 * punch : 1);
  const color = done ? GOLD : '#ffffff';
  return (
    <div
      style={{
        position: 'absolute',
        left: 540 - 170,
        top: 1440,
        width: 340,
        height: 340,
        opacity: appear,
        transform: `scale(${scale})`,
      }}
    >
      <div style={{position: 'absolute', inset: 22, borderRadius: '50%', background: 'radial-gradient(circle, rgba(3,12,22,0.82) 55%, rgba(3,12,22,0) 72%)'}} />
      <Img src={staticFile(`tt/dial/d_${String(Math.min(frame + 1, 150)).padStart(4, '0')}.png`)} style={{position: 'absolute', inset: 0, width: 340, height: 340}} />
      <div
        style={{
          position: 'absolute',
          top: 112,
          width: '100%',
          textAlign: 'center',
          fontFamily,
          fontWeight: 900,
          fontSize: 80,
          color,
          fontVariantNumeric: 'tabular-nums',
          textShadow: done ? '0 0 40px rgba(255,200,60,0.9)' : '0 0 24px rgba(79,227,255,0.5)',
        }}
      >
        {String(mm).padStart(2, '0')}:{String(ss).padStart(2, '0')}
      </div>
      <div style={{position: 'absolute', top: 200, width: '100%', textAlign: 'center', fontFamily, fontWeight: 700, fontSize: 17, letterSpacing: 2.5, color: CYAN, textShadow: '0 0 8px #000, 0 0 4px #000'}}>
        {k.label}
      </div>
    </div>
  );
};

export const TunelTerra: React.FC<z.infer<typeof tunelSchema>> = ({lang}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const words = (lang === 'pt' ? wordsPt : wordsEn).words as Word[];
  // flash e tremida curta quando a bolinha sai do outro lado
  const flash = interpolate(t, [FALL1 - 0.02, FALL1 + 0.04, FALL1 + 0.25], [0, 0.18, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.quad),
  });
  const shake = t > FALL1 && t < FALL1 + 0.35 ? Math.sin(frame * 2.7) * 10 * (1 - (t - FALL1) / 0.35) : 0;
  // leve zoom de entrada (o 3D já tem câmera; isso dá o "punch" do primeiro quadro)
  const push = interpolate(frame, [0, 10], [1.08, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  return (
    <AbsoluteFill style={{backgroundColor: '#01040a', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `translate(${shake}px, ${shake * 0.6}px) scale(${push})`}}>
        <Img src={staticFile(`tt/frames/f_${String(frame).padStart(4, '0')}.png`)} style={{width, height}} />
        <ThreeCanvas width={width} height={height} orthographic camera={{left: -width / 2, right: width / 2, top: height / 2, bottom: -height / 2, near: -100, far: 100, position: [0, 0, 10], zoom: 1}} gl={{alpha: true, premultipliedAlpha: true}} style={{position: 'absolute', inset: 0}}>
          <Sparks frame={frame} />
        </ThreeCanvas>
      </AbsoluteFill>
      <YouTag frame={frame} text={COPY[lang].you} />
      <Captions t={t} frame={frame} words={words} />
      <Counter frame={frame} t={t} lang={lang} />
      <AbsoluteFill style={{background: '#fff6d8', opacity: flash, mixBlendMode: 'screen'}} />
      <Audio src={staticFile(`tt/mix_${lang}.wav`)} />
    </AbsoluteFill>
  );
};

export const _three = THREE;
