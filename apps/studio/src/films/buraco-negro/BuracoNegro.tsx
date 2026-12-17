import {useMemo} from 'react';
import * as THREE from 'three';
import {AbsoluteFill, Audio, Easing, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {loadFont} from '@remotion/google-fonts/Inter';
import timeline from '../../../public/bn/timeline.json';
import {fragmentShader, vertexShader} from './shader';

const {fontFamily} = loadFont('normal', {weights: ['600', '800'], subsets: ['latin', 'latin-ext']});

export const BN_DURATION_S = timeline.duration;
const C = timeline.cues;
const ACCENT = '#ffb066';

// ---------- câmera e parâmetros do mundo, como funções do tempo ----------

type Key = {t: number; v: number};
const ease = Easing.bezier(0.33, 0, 0.15, 1); // pousa desacelerando (quase todo o trajeto no início)
const easeInOut = Easing.bezier(0.45, 0, 0.25, 1);

/** Interpola entre chaves; um par com o mesmo t vira corte seco. */
function track(keys: Key[], t: number, fn = easeInOut): number {
  if (t <= keys[0].t) return keys[0].v;
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (t >= a.t && t < b.t) return interpolate(t, [a.t, b.t], [a.v, b.v], {easing: fn});
  }
  return keys[keys.length - 1].v;
}

const reveal = C.reveal;
const l4 = timeline.lines[3].start;
const l7 = timeline.lines[6].start;
const end = timeline.duration;

const dist: Key[] = [
  {t: 0, v: 110},
  {t: reveal, v: 62},
  {t: reveal, v: 36}, // corte no movimento
  {t: l4, v: 31},
  {t: C.beaming, v: 29},
  {t: C.lens, v: 27},
  {t: C.finale, v: 25},
  {t: C.finale + 2.2, v: 85},
  {t: end, v: 95},
];
const incl: Key[] = [
  {t: 0, v: 84},
  {t: reveal, v: 83},
  {t: reveal, v: 79},
  {t: l4, v: 77},
  {t: C.beaming, v: 76},
  {t: C.lens, v: 82},
  {t: l7, v: 87.5},
  {t: C.finale, v: 88},
  {t: C.finale + 2.6, v: 20},
  {t: end, v: 17},
];
const az: Key[] = [
  {t: 0, v: -8},
  {t: reveal, v: 10},
  {t: reveal, v: 40},
  {t: l4, v: 68},
  {t: C.beaming, v: 104},
  {t: C.lens, v: 132},
  {t: C.finale, v: 160},
  {t: end, v: 188},
];
const disk: Key[] = [
  {t: 0, v: 0.45},
  {t: reveal, v: 0.55},
  {t: reveal, v: 2.0}, // clarão no impacto
  {t: reveal + 0.5, v: 1.2},
  {t: C.finale, v: 1.25},
  {t: end, v: 1.35},
];
const doppler: Key[] = [
  {t: 0, v: 0.3},
  {t: C.beaming, v: 0.3},
  {t: C.beaming + 1.3, v: 1.0},
  {t: end, v: 1.0},
];

function camera(t: number) {
  const d = track(dist, t, ease);
  const th = (track(incl, t, ease) * Math.PI) / 180;
  const ph = (track(az, t, (x) => x) * Math.PI) / 180;
  const pos = new THREE.Vector3(d * Math.sin(th) * Math.cos(ph), d * Math.cos(th), d * Math.sin(th) * Math.sin(ph));
  // leve deslocamento do alvo: o buraco fica no terço superior do quadro vertical
  const target = new THREE.Vector3(0, -d * 0.075, 0);
  const fwd = target.clone().sub(pos).normalize();
  const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
  const up = new THREE.Vector3().crossVectors(right, fwd).normalize();
  // micro-tremor de câmera na mão, determinístico
  const shake = t > reveal && t < reveal + 0.6 ? Math.exp(-(t - reveal) * 7) * 0.012 : 0;
  fwd.add(right.clone().multiplyScalar(Math.sin(t * 91) * shake)).add(up.clone().multiplyScalar(Math.cos(t * 77) * shake));
  return {pos, fwd: fwd.normalize(), right, up};
}

// ---------- cena WebGL ----------

const Hole: React.FC<{t: number; w: number; h: number}> = ({t, w, h}) => {
  const uniforms = useMemo(
    () => ({
      uRes: {value: new THREE.Vector2(w, h)},
      uTime: {value: 0},
      uCamPos: {value: new THREE.Vector3()},
      uCamFwd: {value: new THREE.Vector3()},
      uCamRight: {value: new THREE.Vector3()},
      uCamUp: {value: new THREE.Vector3()},
      uFov: {value: Math.tan((26 * Math.PI) / 180)},
      uDisk: {value: 1},
      uDoppler: {value: 0.3},
      uStars: {value: 1},
      uSpin: {value: 1},
      uFrame: {value: 0},
    }),
    [w, h],
  );
  const cam = camera(t);
  uniforms.uTime.value = t;
  uniforms.uFrame.value = Math.round(t * 30);
  uniforms.uCamPos.value.copy(cam.pos);
  uniforms.uCamFwd.value.copy(cam.fwd);
  uniforms.uCamRight.value.copy(cam.right);
  uniforms.uCamUp.value.copy(cam.up);
  uniforms.uDisk.value = track(disk, t, ease);
  uniforms.uDoppler.value = track(doppler, t);
  uniforms.uFov.value = Math.tan(((t < reveal ? 24 : 27) * Math.PI) / 180);
  uniforms.uStars.value = t > C.finale + 1.5 ? interpolate(t, [C.finale + 1.5, C.finale + 3], [1, 0.35], {extrapolateRight: 'clamp'}) : 1;

  return (
    <mesh frustumCulled={false}>
      <planeGeometry args={[2, 2]} />
      <shaderMaterial vertexShader={vertexShader} fragmentShader={fragmentShader} uniforms={uniforms} depthTest={false} depthWrite={false} />
    </mesh>
  );
};

// ---------- legendas cinéticas no ritmo da fala ----------

type Word = {text: string; start: number; end: number};
type Chunk = {words: Word[]; start: number; end: number};

function chunks(): Chunk[] {
  const out: Chunk[] = [];
  for (const line of timeline.lines) {
    let cur: Word[] = [];
    line.words.forEach((w, i) => {
      cur.push(w);
      const punct = /[,.!?]$/.test(w.text);
      const last = i === line.words.length - 1;
      if (cur.length === 3 || punct || last) {
        out.push({words: cur, start: cur[0].start - 0.06, end: 0});
        cur = [];
      }
    });
  }
  for (let i = 0; i < out.length; i++) {
    const next = out[i + 1];
    const lastWord = out[i].words[out[i].words.length - 1];
    out[i].end = next && next.start - lastWord.end < 0.6 ? next.start : lastWord.end + 0.35;
  }
  return out;
}
const CHUNKS = chunks();

const Captions: React.FC<{t: number}> = ({t}) => {
  const {width, height, fps} = useVideoConfig();
  const chunk = CHUNKS.find((c) => t >= c.start && t < c.end);
  if (!chunk) return null;
  const size = width * 0.074;
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', top: height * 0.7}}>
      <div style={{display: 'flex', gap: size * 0.28, flexWrap: 'wrap', justifyContent: 'center', maxWidth: width * 0.86}}>
        {chunk.words.map((w, i) => {
          const local = (t - (w.start - 0.05)) * fps; // em quadros
          const k = interpolate(local, [0, 6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
          const active = t >= w.start - 0.03 && t < w.end + 0.08;
          return (
            <span
              key={i}
              style={{
                fontFamily,
                fontWeight: 800,
                fontSize: size,
                lineHeight: 1.08,
                letterSpacing: '-0.02em',
                color: active ? ACCENT : 'rgba(255,255,255,0.94)',
                transform: `translateY(${(1 - k) * size * 0.45}px) scale(${1 + (1 - k) * 0.18})`,
                clipPath: `inset(${(1 - k) * 100}% 0 0 0)`,
                textShadow: '0 4px 28px rgba(0,0,0,0.85)',
                display: 'inline-block',
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---------- filme ----------

export const BuracoNegro: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;

  // final: o disco recua e vira um anel desfocado e quente, como uma observação de radiotelescópio
  const obs = interpolate(t, [C.finale + 1.6, C.finale + 3.2], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: easeInOut,
  });
  const filter = `blur(${obs * width * 0.012}px) sepia(${obs * 0.9}) saturate(${1 + obs * 1.6}) hue-rotate(${-obs * 12}deg) brightness(${1 + obs * 0.25})`;

  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <AbsoluteFill style={{filter}}>
        <ThreeCanvas width={width} height={height} dpr={0.6} gl={{antialias: false, preserveDrawingBuffer: true}}>
          <Hole t={t} w={width} h={height} />

        </ThreeCanvas>
      </AbsoluteFill>
      <Captions t={t} />
      <Audio src={staticFile('bn/mix.wav')} />
    </AbsoluteFill>
  );
};
