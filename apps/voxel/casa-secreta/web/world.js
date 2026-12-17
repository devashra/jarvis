// Mundo e linha do tempo da "Casa secreta" (dados puros: usado pelo navegador e pelo Node para o áudio).
// Coordenadas: um bloco = 1 unidade, centro do bloco em inteiros. A grama do terreno plano está em y = 0 (topo em 0.5).

export const TL = {
  hookEnd: 1.1,
  found: [10.35, 14.4], walls: [14.8, 18.1], roof: [18.25, 20.9], chimney: 21.0,
  dig: [28.9, 32.6], carve: [33.7, 37.6], floor: [38.75, 40.4], torches: [40.6, 41.0, 41.4],
  chests: [41.8, 42.15], table: 42.5, cover: 43.4,
  hatchOpen: [45.4, 46.1], hatchClose: [47.3, 47.9],
  flowers: [52.5, 55.3], night: [55.7, 57.4],
  playerDown: [57.5, 61.6], steps1: [62.3, 65.0], stranger: [66.6, 70.6], silence: [71.7, 77.3],
  part2: 81.35, credits: 82.75,
};

// ---------- terreno
function h2(i, j, s) { let h = Math.imul(i | 0, 374761393) ^ Math.imul(j | 0, 668265263) ^ Math.imul(s | 0, 1442695041); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vn(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = h2(xi, yi, s), b = h2(xi + 1, yi, s), c = h2(xi, yi + 1, s), d = h2(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
export const RX = 38, RZ = 38, BOTTOM = -8;
export function heightAt(x, z) {
  const fx = Math.max(0, Math.abs(x) - 18), fz = Math.max(0, Math.abs(z) - 11);
  const d = Math.hypot(fx, fz);
  if (d === 0) return 0;
  let h = (vn(x * .17, z * .17, 3) - .35) * 3 * Math.min(1, d / 4) + Math.max(0, d - 6) * .55 * (0.6 + vn(x * .08, z * .08, 9));
  if (z < -11) h += Math.max(0, -z - 16) * .5;                     // montanhas ao fundo
  if (z > 0) h = Math.min(h, 1 + Math.floor(Math.max(0, z - 26) / 4));  // frente baixa: a câmera vê a casa
  return Math.max(0, Math.min(18, Math.round(h)));
}
export const inCut = (x, y, z) => z >= 1 && z <= 21 && Math.abs(x) <= 14 && y >= -7 && y <= 24;   // fatia removida no corte transversal

// ---------- construção
const blocks = [];    // {k:tipo, x,y,z, a:aparece, r:some}
const add = (k, x, y, z, a = -1, r = 1e9) => { blocks.push({ k, x, y, z, a, r }); return blocks[blocks.length - 1]; };
const key = (x, y, z) => `${x},${y},${z}`;
const removed = new Map();   // posição do terreno -> tempo em que some

function spread(list, [t0, t1]) { const n = list.length; list.forEach((b, i) => { b.a = t0 + (t1 - t0) * (n > 1 ? i / (n - 1) : 0); }); }

// fundação 7x5 de pedregulho
const found = [];
for (let z = -2; z <= 2; z++) for (let x = -3; x <= 3; x++) found.push(add('cobble', x, 1, z));
found.sort((p, q) => (p.z - q.z) * 10 + (p.x - q.x)); spread(found, TL.found);
// paredes: troncos nos cantos, tábuas, vidro, porta aberta na frente (x=0, z=2)
const walls = [];
for (let y = 2; y <= 4; y++) {
  for (let x = -3; x <= 3; x++) for (let z = -2; z <= 2; z++) {
    if (Math.abs(x) !== 3 && Math.abs(z) !== 2) continue;
    if (x === 0 && z === 2 && y <= 3) continue;
    let k = (Math.abs(x) === 3 && Math.abs(z) === 2) ? 'log' : 'plank';
    if (y === 3 && z === 2 && Math.abs(x) === 2) k = 'glass';
    if (y === 3 && Math.abs(x) === 3 && z === 0) k = 'glass';
    walls.push(add(k, x, y, z));
  }
}
walls.sort((p, q) => (p.y - q.y) * 100 + (Math.atan2(p.z, p.x) - Math.atan2(q.z, q.x))); spread(walls, TL.walls);
// telhado em degraus (cumeeira no eixo x) + empenas
const roof = [];
const rows = [[5, 3], [6, 2], [7, 1], [8, 0]];
for (const [y, zz] of rows) for (const s of zz ? [-1, 1] : [1]) for (let x = -4; x <= 4; x++) roof.push(add('roof', x, y, s * zz));
for (const x of [-3, 3]) { for (let z = -2; z <= 2; z++) roof.push(add('plank', x, 5, z)); for (let z = -1; z <= 1; z++) roof.push(add('plank', x, 6, z)); roof.push(add('plank', x, 7, 0)); }
roof.sort((p, q) => (p.y - q.y) * 100 + (p.x - q.x)); spread(roof, TL.roof);
add('cobble', 2, 8, -1, TL.chimney); add('cobble', 2, 9, -1, TL.chimney + .15);

// escavação: entrada em (6,0,0), escada descendo para -x até a sala sob a casa
const digList = [[6, 0], [6, -1], [6, -2], [5, -1], [5, -2], [5, -3], [4, -2], [4, -3], [4, -4]];
digList.forEach(([x, y], i) => removed.set(key(x, y, 0), TL.dig[0] + (TL.dig[1] - TL.dig[0]) * i / (digList.length - 1)));
// sala secreta: x -3..3, z -2..2, y -4..-2 (ar)
const carve = [];
for (let x = 3; x >= -3; x--) for (let y = -2; y >= -4; y--) for (let z = -2; z <= 2; z++) carve.push(key(x, y, z));
carve.forEach((k, i) => removed.set(k, TL.carve[0] + (TL.carve[1] - TL.carve[0]) * i / (carve.length - 1)));
// piso de tábuas no lugar da pedra (y = -5)
const floor = [];
for (let x = -3; x <= 3; x++) for (let z = -2; z <= 2; z++) { floor.push(add('plank', x, -5, z)); }
spread(floor, TL.floor); floor.forEach(b => removed.set(key(b.x, b.y, b.z), b.a));
// a entrada volta como "alçapão" de grama
export const HATCH = { x: 6, y: 0, z: 0 };

// terreno
const terrain = new Map();
for (let x = -RX; x < RX; x++) for (let z = -RZ; z < RZ; z++) {
  const H = heightAt(x, z);
  for (let y = BOTTOM; y <= H; y++) {
    const k = y === H ? 'grass' : y >= H - 2 ? 'dirt' : y === BOTTOM ? 'deep' : 'stone';
    terrain.set(key(x, y, z), k);
  }
}
const solidN = (x, y, z) => { if (y < BOTTOM) return true; const k = key(x, y, z); return terrain.has(k) && !removed.has(k); };
const solidC = (x, y, z) => solidN(x, y, z) && !inCut(x, y, z);
const exposed = (f, x, y, z) => !f(x + 1, y, z) || !f(x - 1, y, z) || !f(x, y + 1, z) || !f(x, y - 1, z) || !f(x, y, z + 1) || !f(x, y, z - 1);
for (const [k, kind] of terrain) {
  const [x, y, z] = k.split(',').map(Number);
  const vis = exposed(solidN, x, y, z) || (!inCut(x, y, z) && exposed(solidC, x, y, z));
  if (!vis) continue;
  if (x === HATCH.x && y === HATCH.y && z === HATCH.z) continue;     // o alçapão é um objeto à parte
  add(kind, x, y, z, -1, removed.has(k) ? removed.get(k) : 1e9);
}

// árvores fora do terreno plano
const trees = [];
for (let i = 0; i < 260; i++) {
  const x = Math.floor(h2(i, 1, 77) * 2 * RX) - RX, z = Math.floor(h2(i, 2, 77) * 2 * RZ) - RZ;
  if (Math.abs(x) < 21 && Math.abs(z) < 13) continue;
  if (z > 0 && Math.abs(x) < 26) continue;                        // corredor das câmeras
  if (Math.abs(x) > RX - 3 || Math.abs(z) > RZ - 3) continue;
  if (trees.some(t => Math.abs(t.x - x) + Math.abs(t.z - z) < 5)) continue;
  const H = heightAt(x, z); if (H > 9) continue;
  trees.push({ x, z, H, h: 4 + Math.floor(h2(i, 3, 77) * 3) });
  if (trees.length > 46) break;
}
// algumas árvores perto da casa (fora do corte: z <= 0)
[[-12, -6], [12, -7], [15, -3], [-9, -9]].forEach(([x, z], i) => trees.push({ x, z, H: heightAt(x, z), h: 5 + (i % 2) }));
for (const t of trees) {
  for (let y = 1; y <= t.h; y++) add('log', t.x, t.H + y, t.z);
  const top = t.H + t.h;
  for (let dx = -2; dx <= 2; dx++) for (let dz = -2; dz <= 2; dz++) for (let dy = -1; dy <= 1; dy++) {
    const r = Math.abs(dx) + Math.abs(dz) + Math.abs(dy) * 1.4;
    if (r > 3.1 || (dx === 0 && dz === 0 && dy < 1)) continue;
    if (h2(t.x * 7 + dx, t.z * 5 + dz + dy * 31, 5) < .12 && r > 2) continue;
    add('leaves', t.x + dx, top + dy, t.z + dz);
  }
  add('leaves', t.x, top + 2, t.z);
}
export { blocks, trees };

// móveis e flores
export const torches = [
  { x: -2, y: -3, z: -2.42, a: TL.torches[0] }, { x: 2, y: -3, z: -2.42, a: TL.torches[1] }, { x: -3.42, y: -3, z: -1, a: TL.torches[2] },
];
export const props = [
  { k: 'chest', x: -1, y: -4, z: -2, a: TL.chests[0] }, { k: 'chest', x: 0, y: -4, z: -2, a: TL.chests[1] },
  { k: 'table', x: 2, y: -4, z: -2, a: TL.table },
];
export const flowers = [];
{
  const spots = [[-5, 3], [-4, 4], [-6, -1], [-5, -3], [5, 3], [4, 4], [7, 3], [-2, 4], [2, 4], [-1, -4], [3, -4], [-4, -4], [8, -2], [-7, 2]];
  spots.forEach(([x, z], i) => flowers.push({ x, z, c: i % 3, a: TL.flowers[0] + (TL.flowers[1] - TL.flowers[0]) * i / (spots.length - 1) }));
}

// ---------- personagens (posição dos pés) : [t, x, y, z, rumo em radianos (0 = olhando para +z)]
export const playerPath = [
  [1.1, -11, .5, 6.5, 1.57], [4.6, -5, .5, 4.5, 1.2], [6.4, -5, .5, 4.5, .66], [9.8, -5.2, .5, 4.6, .7],
  [10.3, -5.5, .5, 4.5, 2.2], [21.0, -5.5, .5, 4.5, 2.4], [21.4, -1.6, .5, 5.8, 0.15], [25.3, -1.6, .5, 5.8, 0.15],
  [27.6, 7.6, .5, 0.6, -1.57], [28.8, 7.6, .5, 0, -1.57], [29.9, 7.6, .5, 0, -1.57], [30.4, 6, -2.5, 0, -1.57],
  [31.4, 6, -2.5, 0, -1.57], [31.7, 5, -3.5, 0, -1.57], [32.5, 5, -3.5, 0, -1.57], [32.9, 4, -4.5, 0, -1.57],
  [33.7, 3, -4.5, -0.5, -1.57], [37.6, -1.5, -4.5, -0.8, -1.57], [38.6, 0, -4.5, -0.4, 3.14], [44.0, 0.5, -4.5, -0.4, 3.14],
  // na superfície plantando flores
  [48.5, -6, .5, 3.6, 0.6], [51.9, -6, .5, 3.6, 0.6], [53.3, -3.5, .5, 3.6, 1.57], [55.3, 3.5, .5, 3.6, 1.57], [56.6, 7.6, .5, 0.4, -1.57],
  [57.5, 7.6, .5, 0, -1.57], [58.4, 6, -2.5, 0, -1.57], [59.3, 5, -3.5, 0, -1.57], [60.2, 4, -4.5, 0, -1.57], [61.6, 0.2, -4.5, -0.6, 0.0],
  [90, 0.2, -4.5, -0.6, 0.0],
];
export const strangerPath = [[0, 17, .5, 0.2, -1.57], [TL.stranger[0], 17, .5, 0.2, -1.57], [TL.stranger[1], 6, .5, 0, -1.57], [90, 6, .5, 0, -1.57]];

export function samplePath(path, t) {
  if (t <= path[0][0]) return { x: path[0][1], y: path[0][2], z: path[0][3], yaw: path[0][4], speed: 0 };
  for (let i = 0; i < path.length - 1; i++) {
    const a = path[i], b = path[i + 1];
    if (t >= a[0] && t <= b[0]) {
      const u = (t - a[0]) / Math.max(1e-6, b[0] - a[0]);
      const d = Math.hypot(b[1] - a[1], b[3] - a[3]);
      let dy = b[4] - a[4]; while (dy > Math.PI) dy -= 2 * Math.PI; while (dy < -Math.PI) dy += 2 * Math.PI;
      return { x: a[1] + (b[1] - a[1]) * u, y: a[2] + (b[2] - a[2]) * u, z: a[3] + (b[3] - a[3]) * u, yaw: a[4] + dy * Math.min(1, u * 3), speed: d / Math.max(1e-6, b[0] - a[0]) };
    }
  }
  const l = path[path.length - 1]; return { x: l[1], y: l[2], z: l[3], yaw: l[4], speed: 0 };
}
// estado de "tempo da cena": o gancho (0 a 1,1 s) mostra um flash do final
export const sceneTime = (t) => t < TL.hookEnd ? 73.2 + t : t;
// corte transversal ligado?
export const cutaway = (t) => t < TL.hookEnd || (t >= 30.35 && t < 44.2) || (t >= 57.4 && t < 66.6) || (t >= 71.7 && t < 81.35);
