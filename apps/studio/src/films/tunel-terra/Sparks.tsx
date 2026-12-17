import {useEffect, useMemo} from 'react';
import * as THREE from 'three';
import {BatchedRenderer, ParticleSystem, RenderMode} from 'three.quarks';
import {
  ColorOverLife,
  ConstantValue,
  Gradient,
  IntervalValue,
  PiecewiseBezier,
  Bezier,
  RandomColor,
  SizeOverLife,
  SphereEmitter,
  Vector3 as QV3,
  Vector4,
} from 'quarks.core';
import track from '../../../public/tt/track.json';

const W = 1080;
const H = 1920;
const DT = 1 / 30;
const SUB = 4; // subpassos por quadro para o rastro sair contínuo

/** Gerador pseudoaleatório com semente: cada quadro do Remotion re-simula do zero e sai idêntico. */
function mulberry32(seed: number) {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)');
  r.addColorStop(0.25, 'rgba(255,255,255,0.75)');
  r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function ballAt(f: number) {
  const i = Math.max(0, Math.min(track.frames.length - 1, Math.floor(f)));
  const j = Math.min(track.frames.length - 1, i + 1);
  const k = f - Math.floor(f);
  const a = track.frames[i];
  const b = track.frames[j];
  const x = a.x + (b.x - a.x) * k;
  const y = a.y + (b.y - a.y) * k;
  return new THREE.Vector3(x * W - W / 2, H / 2 - y * H, 0);
}

/** Rastro de faíscas (three.quarks) que segue a bolinha; explode quando ela sai do outro lado. */
export const Sparks: React.FC<{frame: number}> = ({frame}) => {
  const tex = useMemo(glowTexture, []);
  const group = useMemo(() => {
    // o three.quarks descarta sistemas cujo ancestral mais alto não é uma Scene
    const root = new THREE.Scene();
    const renderer = new BatchedRenderer();
    const material = new THREE.MeshBasicMaterial({map: tex, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false});
    const colors = new Gradient(
      [
        [new QV3(0.75, 1, 1), 0],
        [new QV3(0.3, 0.85, 1), 0.35],
        [new QV3(1, 0.55, 0.15), 1],
      ],
      [
        [1, 0],
        [0.9, 0.4],
        [0, 1],
      ],
    );
    const trail = new ParticleSystem({
      duration: 10,
      looping: false,
      startLife: new IntervalValue(0.35, 0.85),
      startSpeed: new IntervalValue(25, 120),
      startSize: new IntervalValue(6, 20),
      startColor: new RandomColor(new Vector4(0.6, 1, 1, 0.5), new Vector4(0.2, 0.8, 1, 0.35)),
      worldSpace: true,
      emissionOverTime: new ConstantValue(0),
      shape: new SphereEmitter({radius: 6, thickness: 1, arc: Math.PI * 2}),
      material,
      renderMode: RenderMode.BillBoard,
      behaviors: [new ColorOverLife(colors), new SizeOverLife(new PiecewiseBezier([[new Bezier(1, 0.8, 0.4, 0), 0]]))],
    });
    const burst = new ParticleSystem({
      duration: 10,
      looping: false,
      startLife: new IntervalValue(0.35, 0.9),
      startSpeed: new IntervalValue(300, 1200),
      startSize: new IntervalValue(6, 22),
      startColor: new RandomColor(new Vector4(1, 0.85, 0.4, 0.75), new Vector4(0.3, 0.9, 1, 0.6)),
      worldSpace: true,
      emissionOverTime: new ConstantValue(0),
      shape: new SphereEmitter({radius: 10, thickness: 1, arc: Math.PI * 2}),
      material,
      renderMode: RenderMode.BillBoard,
      behaviors: [new ColorOverLife(colors), new SizeOverLife(new PiecewiseBezier([[new Bezier(1, 0.7, 0.3, 0), 0]]))],
    });
    renderer.addSystem(trail);
    renderer.addSystem(burst);
    root.add(trail.emitter, burst.emitter, renderer);

    // simula do quadro 0 até o atual com aleatoriedade fixa
    const realRandom = Math.random;
    Math.random = mulberry32(1234);
    try {
      const exitF = track.fallEnd;
      for (let f = 0; f <= frame; f++) {
        for (let s = 0; s < SUB; s++) {
          const ff = f - 1 + (s + 1) / SUB;
          const p = ballAt(Math.max(0, ff));
          trail.emitter.position.copy(p);
          burst.emitter.position.copy(p);
          const inTunnel = ff > 26 && ff < exitF + 4;
          trail.emissionOverTime = new ConstantValue(inTunnel ? 300 : ff < 26 ? 50 : 0);
          burst.emissionOverTime = new ConstantValue(ff >= exitF && ff < exitF + 2.5 ? 3600 : 0);
          trail.emitter.updateMatrixWorld(true);
          burst.emitter.updateMatrixWorld(true);
          renderer.update(DT / SUB);
        }
      }
    } finally {
      Math.random = realRandom;
    }
    return root;
  }, [frame, tex]);

  useEffect(() => () => {
    group.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.geometry) m.geometry.dispose();
    });
  }, [group]);

  return <primitive object={group} />;
};
