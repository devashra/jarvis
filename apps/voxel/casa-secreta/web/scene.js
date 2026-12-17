// "A casa secreta": cena voxel 3D original (three.js), renderizada quadro a quadro por renderAt(t).
import * as THREE from 'three';
import * as TX from './textures.js';
import { TL, blocks, trees, torches, props, flowers, HATCH, playerPath, strangerPath, samplePath, sceneTime, cutaway, inCut, heightAt, RX, RZ } from './world.js';

// Sem tela de créditos nos vídeos (regra do canal). O render termina em TL.credits.
const SHOW_CREDITS = false;
const OW = 1080, OH = 1920, SC = Number(new URLSearchParams(location.search).get('scale') || 0.75);
const W = Math.round(OW * SC), H = Math.round(OH * SC);
const { clamp, lerp, smooth, easeIO } = TX;
const easeOutBack = (x) => { x = clamp(x, 0, 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const fract = (x) => x - Math.floor(x);
const hsh = (i) => fract(Math.sin(i * 127.1 + 311.7) * 43758.5453);

// ---------------------------------------------------------------- renderer
const glc = document.createElement('canvas'); glc.width = W; glc.height = H;
const renderer = new THREE.WebGLRenderer({ canvas: glc, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const out = document.getElementById('out'); out.width = OW; out.height = OH;
const ctx = out.getContext('2d');

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, OW / OH, 0.1, 1500);
scene.fog = new THREE.Fog(0xb9d3f8, 70, 240);

const hemi = new THREE.HemisphereLight(0xf4f8ff, 0x8d9a78, 2.0); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff3df, 1.5);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -24, right: 24, top: 24, bottom: -24, near: 1, far: 160 });
sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.04; sun.shadow.radius = 2;
scene.add(sun, sun.target);

// ---------------------------------------------------------------- materiais
const lam = (map, o = {}) => new THREE.MeshLambertMaterial({ map, ...o });
const T = TX;
const mGrassSide = lam(T.texGrassSide), mGrassTop = lam(T.texGrassTop), mDirt = lam(T.texDirt);
const stoneTex = T.makeTex(() => T.mul(T.C('#7f7f7f'), .82 + T.rnd() * .3));
const deepTex = T.makeTex(() => T.mul(T.C('#3b3b40'), .7 + T.rnd() * .5));
const roofTex = T.texRoof;
const chestTex = T.makeTex((x, y) => {
  if (y === 6 || y === 7) return T.C('#3a2410');
  if ((x === 7 || x === 8) && y >= 5 && y <= 9) return T.C('#c9c9c9');
  if (x === 0 || x === 15 || y === 0 || y === 15) return T.C('#4a2e12');
  return T.mul(T.C('#9b6a2f'), .85 + T.rnd() * .25);
});
const tableTop = T.makeTex((x, y) => (x % 5 === 0 || y % 5 === 0) ? T.C('#5a3b1c') : T.mul(T.C('#b07a42'), .85 + T.rnd() * .25));
const tableSide = T.makeTex((x, y) => y < 3 ? T.C('#7d5a32') : (x > 3 && x < 12 && y > 5 && y < 12 ? T.C('#4f4f55') : T.mul(T.C('#a77945'), .9 + T.rnd() * .2)));
const MAT = {
  grass: [mGrassSide, mGrassSide, mGrassTop, mDirt, mGrassSide, mGrassSide],
  dirt: mDirt, stone: lam(stoneTex), deep: lam(deepTex), cobble: lam(T.texCobble), plank: lam(T.texPlank),
  roof: lam(roofTex), log: [lam(T.texLogSide), lam(T.texLogSide), lam(T.texLogTop), lam(T.texLogTop), lam(T.texLogSide), lam(T.texLogSide)],
  leaves: lam(T.texLeaves, { alphaTest: .5 }),
  glass: lam(T.texGlass, { transparent: true, depthWrite: false, emissive: new THREE.Color(0xffa63c), emissiveMap: T.texGlass, emissiveIntensity: 0 }),
};
const boxGeo = new THREE.BoxGeometry(1, 1, 1);
const PCOL = { grass: 0x5c9b3b, dirt: 0x7a573c, stone: 0x8a8a8a, deep: 0x444448, cobble: 0x8b8b8b, plank: 0xb48c56, roof: 0x7a4a2e, log: 0x6a5032, leaves: 0x468b2f, glass: 0xcfeaf5 };

// ---------------------------------------------------------------- blocos (instanciados por tipo)
const byKind = {};
for (const b of blocks) (byKind[b.k] ||= []).push(b);
const inst = {};
for (const [k, list] of Object.entries(byKind)) {
  const im = new THREE.InstancedMesh(boxGeo, MAT[k], list.length);
  im.castShadow = k !== 'glass'; im.receiveShadow = true; im.frustumCulled = false;
  im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  scene.add(im); inst[k] = { im, list };
}
const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), v4 = new THREE.Vector3(), s4 = new THREE.Vector3(), e4 = new THREE.Euler();
const ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
let lastStatic = null;
function updateBlocks(ts, cut) {
  for (const k in inst) {
    const { im, list } = inst[k];
    for (let i = 0; i < list.length; i++) {
      const b = list[i];
      if ((cut && inCut(b.x, b.y, b.z)) || ts < b.a || ts >= b.r + 0.14) { im.setMatrixAt(i, ZERO); continue; }
      let s = 1, dy = 0;
      if (b.a > 0 && ts < b.a + 0.3) { const u = (ts - b.a) / 0.3; s = Math.max(0.001, easeOutBack(u)); dy = 0.9 * (1 - u) * (1 - u); }
      if (b.r < 1e8 && ts >= b.r) { s = Math.max(0.001, 1 - (ts - b.r) / 0.14); }
      im.setMatrixAt(i, m4.compose(v4.set(b.x, b.y + dy, b.z), q4.identity(), s4.set(s, s, s)));
    }
    im.instanceMatrix.needsUpdate = true;
  }
}

// alçapão de grama (gira na aresta x = 6.5)
const hatchPivot = new THREE.Group(); hatchPivot.position.set(HATCH.x + 0.5, HATCH.y + 0.5, HATCH.z); scene.add(hatchPivot);
const hatch = new THREE.Mesh(boxGeo, MAT.grass); hatch.position.set(-0.5, -0.5, 0); hatch.castShadow = hatch.receiveShadow = true; hatchPivot.add(hatch);

// tufos de grama e flores do terreno
const tuftMat = new THREE.MeshLambertMaterial({ map: T.tuftTex, alphaTest: .5, side: THREE.DoubleSide });
const planeGeo = new THREE.PlaneGeometry(1, 1); planeGeo.translate(0, 0.5, 0);
function crossed(list, mat) {
  const im = new THREE.InstancedMesh(planeGeo, mat, Math.max(1, list.length * 2)); im.frustumCulled = false;
  list.forEach(([x, y, z, s], i) => {
    for (let j = 0; j < 2; j++) { q4.setFromEuler(e4.set(0, Math.PI / 4 + j * Math.PI / 2, 0)); im.setMatrixAt(i * 2 + j, m4.compose(v4.set(x, y, z), q4, s4.set(s, s, s))); }
  });
  scene.add(im); return im;
}
const tuftsKeep = [], tuftsCut = [];
for (let x = -RX; x < RX; x++) for (let z = -RZ; z < RZ; z++) {
  if (Math.abs(x) <= 4 && Math.abs(z) <= 3) continue;           // casa
  if (x >= 4 && x <= 8 && Math.abs(z) <= 1) continue;            // entrada
  if (hsh(x * 91 + z * 7) > 0.32) continue;
  const p = [x + (hsh(x + z * 13) - .5) * .5, heightAt(x, z) + 0.5, z + (hsh(x * 3 + z) - .5) * .5, 0.7 + hsh(x * z + 5) * 0.4];
  (inCut(x, 0, z) ? tuftsCut : tuftsKeep).push(p);
}
const tuftK = crossed(tuftsKeep, tuftMat), tuftC = crossed(tuftsCut, tuftMat);
// flores plantadas (aparecem uma a uma)
const flowerMats = [T.texPoppy, T.texDand, T.texBlue].map(t => new THREE.MeshLambertMaterial({ map: t, alphaTest: .5, side: THREE.DoubleSide }));
const flowerMeshes = flowers.map(f => {
  const g = new THREE.Group();
  for (let j = 0; j < 2; j++) { const m = new THREE.Mesh(planeGeo, flowerMats[f.c]); m.rotation.y = Math.PI / 4 + j * Math.PI / 2; g.add(m); }
  g.position.set(f.x, 0.5, f.z); scene.add(g); return g;
});

// ---------------------------------------------------------------- móveis, tochas
const chestMat = lam(chestTex), tableMats = [lam(tableSide), lam(tableSide), lam(tableTop), lam(tableSide), lam(tableSide), lam(tableSide)];
const propMeshes = props.map(p => {
  const m = new THREE.Mesh(boxGeo, p.k === 'chest' ? chestMat : tableMats);
  m.userData = p; m.castShadow = m.receiveShadow = true; scene.add(m); return m;
});
const glowTex = T.glowTex;
const torchObjs = torches.map((t, i) => {
  const g = new THREE.Group();
  const stick = new THREE.Mesh(new THREE.BoxGeometry(.12, .55, .12), lam(T.texLogSide)); stick.position.y = -.1; g.add(stick);
  const flame = new THREE.Mesh(new THREE.BoxGeometry(.16, .16, .16), new THREE.MeshBasicMaterial({ color: 0xffc04a })); flame.position.y = .25; g.add(flame);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, color: 0xffb257 }));
  glow.scale.set(1.6, 1.6, 1); glow.position.y = .25; g.add(glow);
  const light = new THREE.PointLight(0xffa64a, 0, 9, 1.6); light.position.y = .3; g.add(light);
  if (t.z < -2) g.rotation.x = -0.35; else g.rotation.z = -0.35;
  g.position.set(t.x, t.y, t.z); scene.add(g);
  return { g, flame, glow, light, a: t.a, i };
});

// ---------------------------------------------------------------- personagens
function faceTex(kind) {
  const cv = document.createElement('canvas'); cv.width = cv.height = 16; const g = cv.getContext('2d');
  if (kind === 'player') {
    g.fillStyle = '#c99068'; g.fillRect(0, 0, 16, 16);
    g.fillStyle = '#4a2c17'; g.fillRect(0, 0, 16, 4); g.fillRect(0, 4, 2, 3); g.fillRect(14, 4, 2, 3);
    g.fillStyle = '#ffffff'; g.fillRect(3, 7, 3, 2); g.fillRect(10, 7, 3, 2);
    g.fillStyle = '#2b5fb0'; g.fillRect(4, 7, 2, 2); g.fillRect(10, 7, 2, 2);
    g.fillStyle = '#a86b4c'; g.fillRect(7, 9, 2, 2);
    g.fillStyle = '#6b3a2a'; g.fillRect(5, 12, 6, 1);
  } else if (kind === 'hair') { g.fillStyle = '#4a2c17'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#5a3820'; for (let i = 0; i < 20; i++) g.fillRect((i * 7) % 16, (i * 5) % 16, 2, 1); }
  else if (kind === 'skin') { g.fillStyle = '#c99068'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#4a2c17'; g.fillRect(0, 0, 16, 5); }
  else if (kind === 'hood') { g.fillStyle = '#30303c'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#050507'; g.fillRect(3, 4, 10, 11); }
  else if (kind === 'cloak') { g.fillStyle = '#2e2e3a'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#3a3a48'; for (let i = 0; i < 16; i += 3) g.fillRect(i, 0, 1, 16); }
  const t = new THREE.CanvasTexture(cv); t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.colorSpace = THREE.SRGBColorSpace; return t;
}
function solid(c) { return new THREE.MeshLambertMaterial({ color: c }); }
function part(w, h, d, mats, py) {
  const geo = new THREE.BoxGeometry(w, h, d); geo.translate(0, py, 0);
  const m = new THREE.Mesh(geo, mats); m.castShadow = true; m.receiveShadow = true; return m;
}
function makeChar(kind) {
  const root = new THREE.Group(), s = kind === 'stranger' ? 1.08 : 0.92;
  const body = new THREE.Group(); root.add(body); body.scale.setScalar(s);
  let headM, bodyM, armM, legM, shoe;
  if (kind === 'player') {
    const hair = new THREE.MeshLambertMaterial({ map: faceTex('hair') }), side = new THREE.MeshLambertMaterial({ map: faceTex('skin') });
    headM = [side, side, hair, solid(0xc99068), new THREE.MeshLambertMaterial({ map: faceTex('player') }), side];
    bodyM = solid(0xe8782a); armM = [solid(0xe8782a), solid(0xe8782a), solid(0xe8782a), solid(0xc99068), solid(0xe8782a), solid(0xe8782a)];
    legM = solid(0x2f4f86); shoe = solid(0x3a3a3a);
  } else {
    const hood = new THREE.MeshLambertMaterial({ map: faceTex('hood') }), c = new THREE.MeshLambertMaterial({ map: faceTex('cloak') });
    headM = [c, c, c, c, hood, c]; bodyM = c; armM = c; legM = c; shoe = solid(0x0c0c10);
  }
  const legL = new THREE.Group(), legR = new THREE.Group(); legL.position.set(-.125, .75, 0); legR.position.set(.125, .75, 0);
  legL.add(part(.25, .75, .25, legM, -.375)); legR.add(part(.25, .75, .25, legM, -.375));
  body.add(legL, legR);
  const torso = part(.5, .75, .28, bodyM, .375); torso.position.y = .75; body.add(torso);
  const armL = new THREE.Group(), armR = new THREE.Group(); armL.position.set(-.375, 1.42, 0); armR.position.set(.375, 1.42, 0);
  armL.add(part(.24, .72, .24, armM, -.33)); armR.add(part(.24, .72, .24, armM, -.33)); body.add(armL, armR);
  const head = new THREE.Group(); head.position.y = 1.5; body.add(head);
  head.add(part(.5, .5, .5, headM, .25));
  let eyes = null;
  if (kind === 'stranger') {
    eyes = new THREE.Group();
    const em = new THREE.MeshBasicMaterial({ color: 0xff2a2a });
    for (const x of [-.11, .11]) { const e = new THREE.Mesh(new THREE.BoxGeometry(.09, .05, .02), em); e.position.set(x, .27, .255); eyes.add(e); }
    const gl = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xff3030, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    gl.scale.set(.55, .3, 1); gl.position.set(0, .27, .3); eyes.add(gl);
    head.add(eyes);
  }
  scene.add(root);
  return { root, legL, legR, armL, armR, head, eyes };
}
const player = makeChar('player'), stranger = makeChar('stranger');
const BUILD = [[10.3, 21.0], [28.8, 33.4], [33.7, 37.6], [38.7, 43.4], [52.5, 55.3]];
function poseChar(c, path, ts, extra = {}) {
  const p = samplePath(path, ts);
  c.root.position.set(p.x, p.y - 0.5, p.z); c.root.rotation.y = p.yaw;
  const walk = Math.min(1, p.speed / 1.6);
  const ph = ts * 9.5;
  c.legL.rotation.x = Math.sin(ph) * .75 * walk; c.legR.rotation.x = -Math.sin(ph) * .75 * walk;
  c.armL.rotation.x = -Math.sin(ph) * .6 * walk; c.armR.rotation.x = Math.sin(ph) * .6 * walk;
  c.root.position.y += Math.abs(Math.sin(ph)) * .06 * walk;
  if (extra.build) c.armR.rotation.x = -0.6 - (0.5 + 0.5 * Math.sin(ts * 15)) * 1.0;
  c.head.rotation.x = extra.look || 0;
  c.head.rotation.y = extra.turn || 0;
}

// ---------------------------------------------------------------- céu, sol, lua, estrelas, nuvens
const skyU = { top: { value: new THREE.Color() }, hor: { value: new THREE.Color() } };
const sky = new THREE.Mesh(new THREE.SphereGeometry(900, 32, 16), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
  vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 hor; varying vec3 vP; void main(){ float h = normalize(vP).y; float k = smoothstep(-0.02, 0.6, h); gl_FragColor = vec4(mix(hor, top, pow(k, 0.7)), 1.0); }',
}));
sky.renderOrder = -10; scene.add(sky);
const sunQ = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshBasicMaterial({ color: 0xfff6c8, fog: false, transparent: true }));
const moonQ = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshBasicMaterial({ color: 0xe6ecff, fog: false, transparent: true }));
scene.add(sunQ, moonQ);
const starGeo = new THREE.BufferGeometry(); const sp = [];
for (let i = 0; i < 700; i++) { const u = hsh(i * 3.1), v = hsh(i * 7.7 + 1); const th = u * Math.PI * 2, ph = Math.acos(1 - v * 0.95); sp.push(800 * Math.sin(ph) * Math.cos(th), 800 * Math.cos(ph), 800 * Math.sin(ph) * Math.sin(th)); }
starGeo.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 2.4, sizeAttenuation: false, transparent: true, fog: false, depthWrite: false }));
scene.add(stars);
const cloudMat = new THREE.MeshLambertMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: .55, transparent: true, opacity: .95 });
const clouds = [];
for (let i = 0; i < 16; i++) {
  const g = new THREE.Group();
  const n = 2 + Math.floor(hsh(i + 50) * 3);
  for (let j = 0; j < n; j++) { const m = new THREE.Mesh(boxGeo, cloudMat); m.scale.set(8 + hsh(i * 9 + j) * 14, 2.5, 6 + hsh(i * 4 + j) * 10); m.position.set(j * 7 - 6, 0, (hsh(i + j * 3) - .5) * 8); g.add(m); }
  g.userData = { x0: (hsh(i * 2.3) - .5) * 400, z0: (hsh(i * 5.1) - .5) * 400 - 60, y: 55 + hsh(i) * 12 };
  scene.add(g); clouds.push(g);
}

// ---------------------------------------------------------------- partículas (cubinhos)
const MAXP = 2200;
const pMesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: 0xffffff }), MAXP);
pMesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(MAXP * 3), 3);
pMesh.frustumCulled = false; scene.add(pMesh);
const glowP = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: 0xfff08a }), 60); glowP.frustumCulled = false; scene.add(glowP);
const events = [];
for (const b of blocks) {
  if (b.a > 0) events.push({ t: b.a + 0.22, x: b.x, y: b.y - 0.45, z: b.z, c: PCOL[b.k], kind: 'place' });
  if (b.r < 1e8) events.push({ t: b.r, x: b.x, y: b.y, z: b.z, c: PCOL[b.k], kind: 'break' });
}
events.push({ t: TL.dig[0], x: 6, y: 0, z: 0, c: PCOL.grass, kind: 'break' });
for (const f of flowers) events.push({ t: f.a + .1, x: f.x, y: 0.55, z: f.z, c: 0x7ac35a, kind: 'place' });
for (const p of props) events.push({ t: p.a + .22, x: p.x, y: p.y - .45, z: p.z, c: 0x9b6a2f, kind: 'place' });
events.push({ t: TL.cover, x: 6, y: 0, z: 0, c: PCOL.grass, kind: 'place' });
const col = new THREE.Color();
function particles(ts, cut) {
  let n = 0;
  const put = (x, y, z, s, c) => { if (n >= MAXP) return; pMesh.setMatrixAt(n, m4.compose(v4.set(x, y, z), q4.identity(), s4.set(s, s, s))); pMesh.setColorAt(n, col.set(c)); n++; };
  for (let ei = 0; ei < events.length; ei++) {
    const e = events[ei]; const age = ts - e.t;
    const life = e.kind === 'place' ? .6 : .8;
    if (age < 0 || age > life) continue;
    if (cut && inCut(Math.round(e.x), Math.round(e.y), Math.round(e.z))) continue;
    const N = e.kind === 'place' ? 7 : 9;
    for (let k = 0; k < N; k++) {
      const a = hsh(ei * 13 + k) * Math.PI * 2, sp = e.kind === 'place' ? 2.2 + hsh(ei + k * 7) * 1.5 : 1.5 + hsh(ei * 3 + k) * 2;
      const vy = e.kind === 'place' ? 1.2 + hsh(k * 5 + ei) : 2.5 + hsh(k + ei * 2) * 2;
      const x = e.x + Math.cos(a) * (0.45 + sp * age), z = e.z + Math.sin(a) * (0.45 + sp * age), y = e.y + vy * age - 6 * age * age;
      put(x, y, z, (e.kind === 'place' ? .11 : .14) * (1 - age / life * .6), e.kind === 'place' ? (k % 2 ? 0xdedad0 : e.c) : e.c);
    }
  }
  // fumaça da chaminé
  if (ts > TL.chimney + .3 && !(ts >= 48.6 && ts < 52.35)) for (let k = 0; k < 10; k++) {
    const t0 = Math.floor((ts - TL.chimney) / .4) * .4 + TL.chimney - k * .4, age = ts - t0;
    if (age < 0 || age > 3.8 || t0 < TL.chimney) continue;
    const s = .25 + age * .18, g = 0.62 + 0.25 * hsh(k + Math.floor(t0 * 10));
    if (!(cut && inCut(2, 10, -1))) put(2 + Math.sin(age * 1.7 + t0) * .3 + age * .35, 10 + age * 1.3, -1 + Math.cos(age + t0) * .2, s, col.setRGB(g, g, g).getHex());
  }
  // poeira caindo do teto da sala (passos em cima)
  for (const [a0, a1] of [TL.steps1, [TL.stranger[0] + .3, TL.stranger[1]]]) {
    if (ts < a0 || ts > a1 + 1.3) continue;
    for (let k = 0; k < 40; k++) {
      const t0 = a0 + k * ((a1 - a0) / 40), age = ts - t0; if (age < 0 || age > 1.3) continue;
      put(-2.5 + hsh(k * 3.3 + a0) * 5, -1.55 - 4 * age * age, -1.8 + hsh(k * 1.7 + a0) * 1.8, .06, 0x9a8a72);
    }
  }
  // poeira do alçapão
  for (const tt of [TL.hatchOpen[0], TL.hatchClose[1]]) {
    const age = ts - tt; if (age < 0 || age > .8) continue;
    for (let k = 0; k < 10; k++) { const a = k / 10 * 6.28; put(6 + Math.cos(a) * (.6 + age * 1.6), .55 + age * 1.2 - 2 * age * age, Math.sin(a) * (.6 + age * 1.6), .1, 0x8f7a5a); }
  }
  for (let i = n; i < MAXP; i++) pMesh.setMatrixAt(i, ZERO);
  pMesh.instanceMatrix.needsUpdate = true; if (pMesh.instanceColor) pMesh.instanceColor.needsUpdate = true;
  // vaga-lumes à noite
  const nf = night(ts);
  for (let i = 0; i < 60; i++) {
    if (nf < .4 || i >= 40) { glowP.setMatrixAt(i, ZERO); continue; }
    const r = 6 + hsh(i) * 14, a = hsh(i * 2) * 6.28 + ts * .1 * (hsh(i * 3) - .5);
    const x = Math.cos(a) * r + Math.sin(ts * .7 + i) * .8, z = Math.sin(a) * r * .8 - 2 + Math.cos(ts * .6 + i * 2) * .8;
    const blink = .5 + .5 * Math.sin(ts * 3 + i * 1.7);
    const hide = cut && inCut(Math.round(x), 1, Math.round(z));
    glowP.setMatrixAt(i, hide ? ZERO : m4.compose(v4.set(x, 1.2 + hsh(i * 5) * 2.2 + Math.sin(ts + i) * .3, z), q4.identity(), s4.setScalar(.07 * blink * nf + .001)));
  }
  glowP.instanceMatrix.needsUpdate = true;
}

// ---------------------------------------------------------------- tempo do dia
function night(ts) { return smooth(TL.night[0], TL.night[1], ts); }
const C3 = (h) => new THREE.Color(h);
const SKY = { dayT: C3(0x5b93f0), dayH: C3(0xb9d3f8), duskT: C3(0x2c3570), duskH: C3(0xf0915a), nT: C3(0x050816), nH: C3(0x141c38) };
function setTimeOfDay(ts) {
  const n = night(ts), dusk = Math.sin(Math.PI * clamp(n, 0, 1));
  const top = SKY.dayT.clone().lerp(SKY.nT, n).lerp(SKY.duskT, dusk * .5);
  const hor = SKY.dayH.clone().lerp(SKY.nH, n).lerp(SKY.duskH, dusk * .7);
  skyU.top.value.copy(top); skyU.hor.value.copy(hor); scene.fog.color.copy(hor);
  hemi.color.set(0xf4f8ff).lerp(C3(0x4a5c9a), n); hemi.groundColor.set(0x8d9a78).lerp(C3(0x1c1c2a), n);
  hemi.intensity = lerp(2.0, 0.95, n);
  const sa = lerp(0.9, -0.15, n);                                  // altura do sol
  const sd = new THREE.Vector3(-0.5 - n * .8, Math.sin(sa) + .05, 0.55).normalize();
  const md = new THREE.Vector3(0.6, 0.75, 0.45).normalize();
  const ld = n < .55 ? sd : md;
  sun.position.copy(ld).multiplyScalar(70); sun.target.position.set(0, 0, 0);
  sun.color.set(0xfff3df).lerp(C3(0xff9a5a), dusk).lerp(C3(0x9fb4ff), smooth(.5, 1, n));
  sun.intensity = n < .55 ? lerp(1.5, 0.2, smooth(0, .55, n)) : lerp(0.15, 0.8, smooth(.55, 1, n));
  sunQ.position.copy(sd).multiplyScalar(700); sunQ.lookAt(0, 0, 0); sunQ.material.opacity = 1 - smooth(.4, .7, n);
  moonQ.position.copy(md).multiplyScalar(700); moonQ.lookAt(0, 0, 0); moonQ.material.opacity = smooth(.5, .9, n);
  stars.material.opacity = smooth(.55, 1, n);
  cloudMat.emissiveIntensity = lerp(.55, .02, n); cloudMat.opacity = lerp(.95, .35, n);
  MAT.glass.emissiveIntensity = lerp(0, 1.4, smooth(.3, .9, n)) * (ts > TL.torches[0] ? 1 : 0);
  renderer.toneMappingExposure = 1;
}

// ---------------------------------------------------------------- câmera
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const SHOTS = [
  [0, 1.1, V(3.1, -0.6, 12.5), V(3.1, -0.8, 11.2), V(3.1, -1.0, 0), V(3.1, -1.1, 0), 60, 900],
  [1.1, 6.4, V(-34, 30, 44), V(-13, 5.5, 17), V(0, 3, 0), V(-4.5, 1.6, 3.5), 50],
  [6.4, 10.25, V(-1.2, 2.5, 9.5), V(-2.6, 2.2, 8.4), V(-5, 1.6, 4.5), V(-5, 1.7, 4.4), 45],
  [10.25, 14.75, 'orbit', { r: 13, h0: 4, h1: 5, a0: 0.75, a1: 0.2, tgt: V(0, 1.2, 0) }, null, null, 50],
  [14.75, 21.35, V(9, 3.5, 13.5), V(11, 10, 16), V(0, 2.6, 0), V(0, 4.2, 0), 50],
  [21.35, 25.3, V(-9.5, 5, 19), V(-6.5, 4, 15.5), V(0, 3.2, 0), V(0, 2.8, 0), 50],
  [25.3, 28.75, V(13.5, 4.5, 8.5), V(11.5, 2.8, 5.5), V(3.5, 2.5, 0), V(6.2, 0.2, 0), 50],
  [28.75, 30.35, V(11, 2.6, 4.6), V(10.4, 2.1, 3.8), V(6, -0.2, 0), V(6, -0.6, 0), 50],
  [30.35, 37.7, V(4.2, -1.6, 12.5), V(1.2, -2.0, 11.5), V(4.0, -2.6, 0), V(1.0, -2.8, 0), 60],
  [37.7, 44.2, V(-2.6, -2.4, 10.5), V(1.6, -2.7, 9.4), V(0, -3.2, -1), V(0.4, -3.3, -1.2), 50],
  [44.2, 48.6, V(9.8, 2.4, 4.8), V(9.2, 1.9, 3.8), V(6, 0.4, 0), V(6, 0.2, 0), 50],
  [48.6, 52.35, V(0.01, 46, 7), V(0.01, 37, 3.5), V(0, 0, 0), V(0, 0, 0), 45],
  [52.35, 55.7, V(-11, 3.2, 10.5), V(-3, 2.6, 11.5), V(-1, 1.2, 0), V(2.5, 1.2, 0), 50],
  [55.7, 57.4, V(-6, 14, 26), V(-4, 12, 23), V(0, 3, 0), V(0, 3, 0), 50],
  [57.4, 62.1, V(4.6, -1.4, 12.8), V(1.6, -2.0, 11.6), V(4.4, -2.4, 0), V(1.4, -2.8, 0), 60],
  [62.1, 66.6, V(1.0, -3.6, 4.6), V(0.6, -3.7, 3.4), V(0.2, -3.3, -0.6), V(0.2, -3.2, -0.6), 48],
  [66.6, 71.7, V(3.0, 0.9, 7.0), V(3.4, 0.9, 6.2), V(13, 2.8, 0), V(6.2, 2.4, 0), 50],
  [71.7, 77.3, V(3.3, -0.5, 15), V(3.3, -0.8, 12.6), V(3.3, -1.0, 0), V(3.3, -1.1, 0), 60, 900],
  [77.3, 81.35, V(3.2, 1.3, 2.4), V(3.7, 1.4, 1.6), V(6, 1.75, 0), V(6, 1.7, 0), 45],
  [81.35, 99, V(15, 8, 19), V(24, 15, 30), V(3, 1, 0), V(3, 2, 0), 50],
];
const shake = (t, a) => V(Math.sin(t * 37) * a, Math.sin(t * 29 + 1) * a, 0);
function setCamera(t) {
  const s = SHOTS.find(s => t >= s[0] && t < s[1]) || SHOTS[SHOTS.length - 1];
  const u = easeIO((t - s[0]) / (s[1] - s[0]));
  let p, tg;
  if (s[2] === 'orbit') {
    const o = s[3], a = lerp(o.a0, o.a1, u);
    p = V(Math.sin(a) * o.r, lerp(o.h0, o.h1, u), Math.cos(a) * o.r); tg = o.tgt.clone();
  } else { p = s[2].clone().lerp(s[3], u); tg = s[4].clone().lerp(s[5], u); }
  // tremor nos passos do estranho e no susto final
  if (t > 62.2 && t < 65.2) p.add(shake(t, .03));
  if (t > TL.stranger[0] && t < TL.stranger[1] + .2) p.add(shake(t, .025));
  camera.fov = s[6]; camera.updateProjectionMatrix();
  camera.position.copy(p); camera.lookAt(tg);
  return s;
}

// ---------------------------------------------------------------- sobreposição 2D (legendas, títulos, créditos)
let TLN = null, CURSHOT = null;
const chunksOf = (words) => {
  const out = []; let cur = [];
  for (const w of words) { cur.push(w); const len = cur.map(x => x[0]).join(' ').length; if (cur.length >= 3 || len >= 16 || /[.?!:,]$/.test(w[0])) { out.push(cur); cur = []; } }
  if (cur.length) out.push(cur); return out;
};
function strokeText(txt, x, y, size, fill, lw = 14, font = 'Pixel') {
  ctx.font = `${size}px ${font}`; ctx.lineJoin = 'round'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.lineWidth = lw; ctx.strokeStyle = '#120d08'; ctx.strokeText(txt, x, y);
  ctx.fillStyle = fill; ctx.fillText(txt, x, y);
}
function captions(t) {
  if (!TLN || t >= TL.part2) return;
  const L = TLN.lines.find(l => t >= l.start - 0.08 && t <= l.end + 0.3);
  if (!L) return;
  const ch = chunksOf(L.words);
  let ci = ch.findIndex(c => t < c[c.length - 1][2] + 0.02); if (ci < 0) ci = ch.length - 1;
  const c = ch[ci];
  const size = 92, y = (CURSHOT && CURSHOT[7]) || 1330;
  ctx.font = `${size}px Pixel`;
  const parts = c.map(w => w[0].toUpperCase());
  const gap = size * .45; const widths = parts.map(p => ctx.measureText(p).width);
  const total = widths.reduce((a, b) => a + b, 0) + gap * (parts.length - 1);
  const appear = c[0][1];
  if (t < appear - 0.12) return;
  const k = Math.max(.001, easeOutBack(clamp((t - appear + .12) / .16, 0, 1)));
  let act = 0; c.forEach((w, i) => { if (t >= w[1] - 0.03) act = i; });
  ctx.save(); ctx.translate(OW / 2, y); ctx.scale(k, k);
  let x = -total / 2;
  c.forEach((w, i) => {
    const active = i === act;
    const pop = active ? 1 + 0.07 * (1 - clamp((t - w[1]) / .15, 0, 1)) : 1;
    ctx.save(); ctx.translate(x + widths[i] / 2, 0); ctx.scale(pop, pop);
    strokeText(parts[i], 0, 0, size, active ? '#ffd23f' : '#ffffff', 16);
    ctx.restore();
    x += widths[i] + gap;
  });
  ctx.restore();
}
function vignette(strength, color = '0,0,0') {
  const g = ctx.createRadialGradient(OW / 2, OH / 2, OH * .28, OW / 2, OH / 2, OH * .72);
  g.addColorStop(0, `rgba(${color},0)`); g.addColorStop(1, `rgba(${color},${strength})`);
  ctx.fillStyle = g; ctx.fillRect(0, 0, OW, OH);
}
function overlay(t, shot) {
  vignette(.35);
  // tensão: vinheta vermelha pulsando com o coração
  if (t > 62 && t < TL.part2 + 1.5 || t < TL.hookEnd) {
    const beat = Math.pow(Math.max(0, Math.sin((t - 71.7) * Math.PI / .85)), 8);
    const base = t < TL.hookEnd ? .35 : smooth(62, 72, t) * .25;
    vignette(base + (t > 71.7 && t < 77.3 ? beat * .35 : 0), '120,0,0');
  }
  // gancho
  if (t < TL.hookEnd + .15) {
    const a = 1 - smooth(TL.hookEnd - .1, TL.hookEnd + .15, t);
    ctx.globalAlpha = a;
    const j = Math.sin(t * 60) * 4;
    strokeText('O QUE TEM', OW / 2 + j, 360, 118, '#ffffff', 20);
    strokeText('AQUI EMBAIXO?', OW / 2 - j, 490, 118, '#ffd23f', 20);
    ctx.globalAlpha = 1;
  }
  // flash nas transições do gancho e dos cortes transversais
  for (const ft of [TL.hookEnd, 30.35, 44.2, 57.4, 66.6, 71.7, 77.3]) {
    const a = 1 - (t - ft) / .22; if (t >= ft && a > 0) { ctx.fillStyle = `rgba(255,255,255,${a * (ft === TL.hookEnd ? .9 : .45)})`; ctx.fillRect(0, 0, OW, OH); }
  }
  captions(t);
  // parte 2?
  // Regra do Daniel (17/12/2026): sem tela de créditos; o vídeo termina no "PARTE 2?".
  if (t >= TL.part2 && (SHOW_CREDITS ? t < TL.credits + .3 : true)) {
    const u = clamp((t - TL.part2) / .25, 0, 1), a = SHOW_CREDITS ? 1 - smooth(TL.credits, TL.credits + .3, t) : 1;
    ctx.globalAlpha = a; ctx.save(); ctx.translate(OW / 2, 900); ctx.scale(easeOutBack(u) , easeOutBack(u));
    strokeText('PARTE 2?', Math.sin(t * 50) * 5, 0, 170, '#ff4040', 24); ctx.restore(); ctx.globalAlpha = 1;
  }
  // créditos (desligado: créditos e licenças vão na descrição do post)
  if (SHOW_CREDITS && t >= TL.credits) {
    const a = smooth(TL.credits, TL.credits + .4, t);
    ctx.fillStyle = `rgba(6,8,14,${.82 * a})`; ctx.fillRect(0, 0, OW, OH);
    ctx.globalAlpha = a;
    strokeText('CRÉDITOS', OW / 2, 560, 96, '#ffd23f', 14);
    const lines = [
      ['Roteiro, animação e edição', 'J.A.R.V.I.S. · Viana Enterprise'],
      ['Narração', 'Kokoro TTS (voz local, Apache-2.0)'],
      ['Motor 3D', 'three.js (MIT)'],
      ['Base voxel e texturas', 'claude-animation-skills · Artem Novitckii (MIT)'],
      ['Fonte', 'Pixelify Sans (SIL OFL 1.1)'],
      ['Trilha e efeitos', 'sintetizados por código'],
    ];
    lines.forEach(([a1, b1], i) => {
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.font = '40px Inter'; ctx.fillStyle = '#9fb2d8'; ctx.fillText(a1, OW / 2, 720 + i * 120);
      ctx.font = '46px Inter'; ctx.fillStyle = '#ffffff'; ctx.fillText(b1, OW / 2, 768 + i * 120);
    });
    ctx.font = '34px Inter'; ctx.fillStyle = '#8a93a8';
    ctx.fillText('Animação original, sem afiliação com nenhum jogo ou marca.', OW / 2, 1480);
    ctx.globalAlpha = 1;
  }
}

// ---------------------------------------------------------------- quadro
function renderAt(t) {
  const ts = sceneTime(t), cut = cutaway(t);
  setTimeOfDay(ts);
  updateBlocks(ts, cut);
  const dk = cut ? .62 : 1; MAT.stone.color.setScalar(dk); MAT.dirt.color.setScalar(dk); MAT.deep.color.setScalar(dk); mDirt.color.setScalar(dk);
  tuftC.visible = !cut && !(t >= 66.6 && t < 71.7);
  // alçapão
  let ang = 0;
  if (ts >= TL.hatchOpen[0] && ts < TL.hatchClose[1]) ang = easeOutBack(clamp((ts - TL.hatchOpen[0]) / (TL.hatchOpen[1] - TL.hatchOpen[0]), 0, 1)) * (1 - easeIO(clamp((ts - TL.hatchClose[0]) / (TL.hatchClose[1] - TL.hatchClose[0]), 0, 1)));
  hatchPivot.rotation.z = -ang * 1.9;
  hatchPivot.visible = (ts < TL.dig[0] || ts >= TL.cover) && !(cut && inCut(6, 0, 0));
  if (ts >= TL.cover && ts < TL.cover + .3) { const u = (ts - TL.cover) / .3; hatch.scale.setScalar(Math.max(.001, easeOutBack(u))); } else hatch.scale.setScalar(1);
  // flores
  flowerMeshes.forEach((g, i) => { const f = flowers[i]; const u = clamp((ts - f.a) / .3, 0, 1); g.scale.setScalar(Math.max(.001, easeOutBack(u)) * .8); g.visible = ts >= f.a && !(cut && inCut(f.x, 0, f.z)); });
  // móveis e tochas
  propMeshes.forEach(m => { const p = m.userData; const u = clamp((ts - p.a) / .3, 0, 1); m.visible = ts >= p.a; m.scale.set(.88, .88, .88).multiplyScalar(Math.max(.001, easeOutBack(u))); m.position.set(p.x, p.y - .06 + (1 - u) * .8, p.z); });
  torchObjs.forEach(o => {
    const on = ts >= o.a; o.g.visible = on;
    const fl = .85 + .15 * Math.sin(ts * 17 + o.i * 2) * Math.sin(ts * 7.3 + o.i);
    const k = on ? clamp((ts - o.a) / .25, 0, 1) : 0;
    o.light.intensity = 7 * k * fl; o.glow.scale.setScalar(1.5 * fl * k + .001); o.flame.scale.setScalar(.8 + .3 * fl);
  });
  // personagens
  const building = BUILD.some(([a, b]) => ts >= a && ts <= b);
  poseChar(player, playerPath, ts, { build: building, look: ts > 62.6 ? -0.55 : 0 });
  player.root.visible = !(cut && inCut(Math.round(player.root.position.x), Math.round(player.root.position.y), Math.round(player.root.position.z)));
  stranger.root.visible = ts >= TL.stranger[0] - .1;
  poseChar(stranger, strangerPath, ts, { look: ts > 74 ? 0.55 * smooth(74, 75.5, ts) : 0, turn: 0 });
  stranger.eyes.scale.setScalar(1);
  // nuvens
  clouds.forEach(g => { const d = g.userData; g.position.set(((d.x0 + ts * 1.6 + 220) % 440) - 220, d.y, d.z0); });
  particles(ts, cut);
  const shot = setCamera(t);
  renderer.render(scene, camera);
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(glc, 0, 0, OW, OH);
  CURSHOT = shot; overlay(t, shot);
  return out.toDataURL('image/jpeg', 0.9);
}

async function init() {
  const fonts = [new FontFace('Pixel', 'url(fonts/PixelifySans-700-normal.woff2)'), new FontFace('Inter', 'url(fonts/inter-700-normal.woff2)')];
  for (const f of fonts) { await f.load(); document.fonts.add(f); }
  TLN = await (await fetch('timeline.json')).json();
  renderAt(10); // compila shaders
}
window.renderAt = renderAt;
window.ready = init().then(() => true);

// miniatura (capa) vertical
window.thumb = (t) => {
  const ts = 75.0;
  renderAt(t);                       // estado da cena e câmera
  // câmera própria da capa
  camera.fov = 58; camera.updateProjectionMatrix(); camera.position.set(2.0, -0.4, 14.5); camera.lookAt(2.0, -1.2, 0);
  renderer.render(scene, camera);
  ctx.drawImage(glc, 0, 0, OW, OH);
  vignette(.55); vignette(.25, '140,0,0');
  strokeText('CONSTRUÍ UMA', OW / 2, 250, 104, '#ffffff', 20);
  strokeText('CASA SECRETA', OW / 2, 390, 132, '#ffd23f', 24);
  strokeText('...E ALGUÉM', OW / 2, 1500, 110, '#ffffff', 20);
  strokeText('DESCOBRIU', OW / 2, 1640, 132, '#ff4040', 24);
  // seta vermelha apontando para a sala
  ctx.save(); ctx.strokeStyle = '#ff3030'; ctx.fillStyle = '#ff3030'; ctx.lineWidth = 22; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(880, 760); ctx.quadraticCurveTo(820, 980, 640, 1080); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(600, 1100); ctx.lineTo(690, 1020); ctx.lineTo(700, 1125); ctx.closePath(); ctx.fill(); ctx.restore();
  return out.toDataURL('image/jpeg', 0.93);
};
