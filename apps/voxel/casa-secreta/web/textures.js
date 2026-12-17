// Texturas 16x16 procedurais. Trecho adaptado de claude-animation-skills/skills/minecraft/template.html (MIT, Artem Novitckii).
import * as THREE from "three";
let seed = 23;
const rnd = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const lerp = (a, b, x) => a + (b - a) * x;
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const easeIO = (x) => { x = clamp(x, 0, 1); return x < .5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2; };
const D2R = Math.PI / 180;
// stateless hash + value noise (for terrain / clouds)
function hash2(i, j, s) { let h = Math.imul(i | 0, 374761393) ^ Math.imul(j | 0, 668265263) ^ Math.imul(s | 0, 1442695041); h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash2(xi, yi, s), b = hash2(xi + 1, yi, s), c = hash2(xi, yi + 1, s), d = hash2(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}

const C = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const pick = (arr, w) => { if (!w) return arr[Math.floor(rnd() * arr.length)]; let s = 0; for (const x of w) s += x; let r = rnd() * s; for (let i = 0; i < arr.length; i++) { r -= w[i]; if (r <= 0) return arr[i]; } return arr[arr.length - 1]; };
const mul = (c, k) => [clamp(Math.round(c[0] * k), 0, 255), clamp(Math.round(c[1] * k), 0, 255), clamp(Math.round(c[2] * k), 0, 255)];
function makeTex(draw, { mip = true, wrap = false } = {}) {
  const cv = document.createElement('canvas'); cv.width = cv.height = 16;
  const ctx = cv.getContext('2d'); const img = ctx.createImageData(16, 16);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    const p = draw(x, y), k = (y * 16 + x) * 4;
    img.data[k] = p[0]; img.data[k + 1] = p[1]; img.data[k + 2] = p[2]; img.data[k + 3] = p.length > 3 ? p[3] : 255;
  }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter;
  t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.NearestFilter; t.generateMipmaps = mip;
  t.anisotropy = 8;
  if (wrap) { t.wrapS = t.wrapT = THREE.RepeatWrapping; }
  return t;
}
const GREENS = ['#5c9b3b', '#65a443', '#6fad4b', '#558f37', '#79b655', '#4c8631'].map(C), GW = [3, 3, 2, 2, 1, 1];
const DIRT = ['#866043', '#7a573c', '#96704d', '#6b4a31', '#8d6849', '#5f432c'].map(C);
const texGrassTop = makeTex(() => pick(GREENS, GW));
const dripD = Array.from({ length: 16 }, () => 3 + (rnd() < .55 ? 1 : 0) + (rnd() < .22 ? 1 : 0));
const texGrassSide = makeTex((x, y) => y < dripD[x] ? mul(pick(GREENS, GW), .92) : (rnd() < .05 ? C('#7d7a76') : pick(DIRT)));
const texDirt = makeTex(() => rnd() < .04 ? C('#7d7a76') : pick(DIRT));
// cobblestone: jittered voronoi stones with dark mortar
const cobPts = Array.from({ length: 10 }, () => [rnd() * 16, rnd() * 16, .78 + rnd() * .4]);
const texCobble = makeTex((x, y) => {
  let d1 = 99, d2 = 99, k1 = 0;
  for (let i = 0; i < cobPts.length; i++) for (let ox = -16; ox <= 16; ox += 16) for (let oy = -16; oy <= 16; oy += 16) {
    const d = Math.hypot(x + .5 - cobPts[i][0] - ox, y + .5 - cobPts[i][1] - oy);
    if (d < d1) { d2 = d1; d1 = d; k1 = i; } else if (d < d2) d2 = d;
  }
  if (d2 - d1 < 1.15) return mul(C('#4e4e4e'), .9 + rnd() * .2);
  return mul(C('#8b8b8b'), cobPts[k1][2] * (.9 + rnd() * .2) * (d1 < 1.6 ? 1.08 : 1));
});
function planks(pal, seam, seed0) {
  const offs = [3 + Math.floor(rnd() * 4), 9 + Math.floor(rnd() * 4), 1 + Math.floor(rnd() * 4), 7 + Math.floor(rnd() * 5)];
  const tone = Array.from({ length: 4 * 8 }, () => .9 + rnd() * .2);
  return makeTex((x, y) => {
    const b = Math.floor(y / 4);
    if (y % 4 === 3) return mul(C(seam), .95 + rnd() * .1);
    if (x === offs[b]) return mul(C(seam), 1.1);
    const c = pick(pal);
    return mul(c, tone[b * 8 + (x >> 1)] * (.95 + rnd() * .08));
  });
}
const texPlank = planks(['#b48c56', '#a7814d', '#bd975e', '#9e7848'].map(C), '#6f5333');
const texRoof = planks(['#7a4a2e', '#6d4128', '#855236', '#633a23'].map(C), '#3f2414');
const barkTone = Array.from({ length: 16 }, () => pick(['#6a5032', '#5c4429', '#4d3820', '#76593a']));
const texLogSide = makeTex((x, y) => rnd() < .16 ? mul(C(barkTone[x]), .72) : mul(C(barkTone[x]), .92 + rnd() * .16));
const texLogTop = makeTex((x, y) => {
  const d = Math.max(Math.abs(x - 7.5), Math.abs(y - 7.5));
  if (d > 6.5) return mul(C(barkTone[(x + y) & 15]), .95);
  return mul(C(Math.floor(d) % 2 ? '#b2915b' : '#987745'), .94 + rnd() * .1);
});
const LEAF = ['#3c7b28', '#468b2f', '#306b21', '#295d1b', '#549a3b'].map(C);
const texLeaves = makeTex(() => rnd() < .13 ? [0, 0, 0, 0] : pick(LEAF), { mip: false });
const texLeavesFar = makeTex(() => mul(pick(LEAF), .92));
const texGlass = makeTex((x, y) => {
  if (x === 0 || x === 15 || y === 0 || y === 15) return [222, 240, 248, 255];
  if ((x - y === 3 && x > 4 && x < 10) || (x - y === 6 && x > 8 && x < 12) || (x - y === -5 && x > 2 && x < 6)) return [255, 255, 255, 200];
  return [196, 228, 242, 46];
}, { mip: false });
const texLantern = makeTex((x, y) => {
  if (y < 3) return (x > 4 && x < 11) ? C('#3b3b44') : [0, 0, 0, 0];
  if (x < 2 || x > 13) return [0, 0, 0, 0];
  if (x < 4 || x > 11 || y < 5 || y > 13) return mul(C('#3d3d46'), .9 + rnd() * .2);
  return pick(['#ffd66e', '#ffbe48', '#ffe7a0', '#ffc95a'].map(C));
}, { mip: false });
const tuftTex = makeTex((x, y) => [0, 0, 0, 0], { mip: true });
{ // draw grass tuft blades
  const cv = tuftTex.image, ctx = cv.getContext('2d'), img = ctx.getImageData(0, 0, 16, 16);
  for (let x = 0; x < 16; x++) {
    if (rnd() < .3) continue;
    const h = 4 + Math.floor(rnd() * 10);
    for (let k = 0; k < h; k++) { const y = 15 - k, c = mul(pick(GREENS, GW), .8 + .3 * (k / h)), q = (y * 16 + x) * 4; img.data[q] = c[0]; img.data[q + 1] = c[1]; img.data[q + 2] = c[2]; img.data[q + 3] = 255; }
  }
  ctx.putImageData(img, 0, 0); tuftTex.needsUpdate = true;
}
function flowerTex(petal, center) {
  return makeTex((x, y) => {
    const stem = (x === 7 || x === 8) && y >= 8;
    const leaf = (y === 11 && (x === 5 || x === 6)) || (y === 12 && (x === 9 || x === 10));
    if (y >= 3 && y <= 7 && x >= 5 && x <= 10 && !((y === 3 || y === 7) && (x === 5 || x === 10))) return (y === 5 && (x === 7 || x === 8)) ? C(center) : mul(C(petal), .85 + rnd() * .25);
    if (stem || leaf) return mul(C('#3f8a2c'), .9 + rnd() * .2);
    return [0, 0, 0, 0];
  }, { mip: true });
}
const texPoppy = flowerTex('#d1202c', '#2b1b12'), texDand = flowerTex('#f2d22b', '#d48a10'), texBlue = flowerTex('#4b7bea', '#e8e2a0');
// soft warm glow sprite
const glowTex = (() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 64; const g = cv.getContext('2d');
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,214,130,1)'); gr.addColorStop(.35, 'rgba(255,170,70,.55)'); gr.addColorStop(1, 'rgba(255,140,40,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
})();

export { rnd, clamp, lerp, smooth, easeIO, vnoise, hash2, makeTex, C, mul, pick, texGrassTop, texGrassSide, texDirt, texCobble, planks, texPlank, texRoof, texLogSide, texLogTop, texLeaves, texLeavesFar, texGlass, texLantern, tuftTex, flowerTex, texPoppy, texDand, texBlue, glowTex, GREENS, GW, DIRT };
