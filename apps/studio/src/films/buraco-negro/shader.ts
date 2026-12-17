// Buraco negro de Schwarzschild por traçado de raios: lente gravitacional real (geodésicas de fótons
// integradas passo a passo), disco de acreção fino com gradiente de temperatura, efeito Doppler
// relativístico (o lado que se aproxima brilha mais) e céu procedural. Unidades: raio de Schwarzschild = 1.

export const vertexShader = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

export const fragmentShader = /* glsl */ `
precision highp float;
varying vec2 vUv;

uniform vec2 uRes;
uniform float uTime;      // segundos do filme
uniform vec3 uCamPos;
uniform vec3 uCamFwd;
uniform vec3 uCamRight;
uniform vec3 uCamUp;
uniform float uFov;       // tangente da metade do campo vertical
uniform float uDisk;      // brilho do disco (0..1.6)
uniform float uDoppler;   // 0 = sem Doppler, 1 = físico
uniform float uStars;     // brilho do céu
uniform float uSpin;      // velocidade visual de rotação do disco
uniform float uFrame;     // quadro, para o grão de filme

const float R_IN = 3.0;   // órbita circular estável mais interna (ISCO)
const float R_OUT = 15.0;

float hash12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float hash13(vec3 p3) {
  p3 = fract(p3 * 0.1031);
  p3 += dot(p3, p3.zyx + 31.32);
  return fract((p3.x + p3.y) * p3.z);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), u.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 5; i++) { v += a * noise(p); p = p * 2.03 + 17.1; a *= 0.5; }
  return v;
}

// céu: três camadas de estrelas com cores de temperatura e uma faixa galáctica tênue
vec3 sky(vec3 d) {
  vec3 col = vec3(0.0);
  for (int layer = 0; layer < 3; layer++) {
    float k = 170.0 + float(layer) * 140.0;
    vec3 c = floor(d * k);
    float h = hash13(c + float(layer) * 7.7);
    if (h > 0.982) {
      vec3 jitter = vec3(hash13(c + 1.3), hash13(c + 2.1), hash13(c + 3.7)) - 0.5;
      vec3 center = normalize((c + 0.5 + jitter * 0.7) / k);
      float dist = length(d - center) * k;
      float tw = 0.75 + 0.25 * sin(uTime * (1.0 + 3.0 * h) + h * 50.0);
      float m = exp(-dist * dist * 16.0) * tw * (h - 0.982) * 50.0;
      vec3 tint = mix(vec3(1.0, 0.78, 0.6), vec3(0.65, 0.8, 1.0), hash13(c + 9.1));
      col += tint * m;
    }
  }
  float band = exp(-pow(d.y * 0.6 + d.x * 0.35, 2.0) * 14.0);
  float neb = fbm(d.xz * 3.0 + d.y * 2.0);
  col += band * (0.02 + 0.06 * neb) * vec3(0.55, 0.5, 0.75);
  col += pow(neb, 3.0) * 0.025 * vec3(0.25, 0.35, 0.6);
  return col * uStars;
}

vec3 aces(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

// cor de corpo negro aproximada (temperatura relativa 0..~1.6)
vec3 blackbody(float t) {
  t = max(t, 0.0);
  vec3 c = vec3(1.0, 0.42 * t + 0.18 * t * t, 0.12 * t * t * t);
  c = mix(vec3(0.55, 0.08, 0.01) * t, c, smoothstep(0.15, 0.6, t));
  return c * (0.25 + t * t);
}

vec4 diskSample(vec3 p, vec3 rayDir) {
  float r = length(p.xz);
  if (r < R_IN || r > R_OUT) return vec4(0.0);
  float ang = atan(p.z, p.x);
  float omega = uSpin * pow(r, -1.5) * 6.0;              // rotação kepleriana (visual)
  float a = ang + uTime * omega;
  float lr = log(r);
  vec2 q = vec2(lr * 7.0, a * 2.0);
  vec2 warp = vec2(fbm(q + 3.1), fbm(q + 8.7));                 // turbulência (domain warping)
  float streaks = fbm(q * vec2(1.0, 1.0) + warp * 1.6) * 0.8 + fbm(vec2(lr * 26.0, a * 6.0) + warp * 2.5) * 0.45;
  streaks = pow(streaks, 1.6) * 1.9;
  float rings = 0.9 + 0.1 * sin(lr * 45.0 + warp.x * 6.0);
  float temp = pow(R_IN / r, 0.75) * 1.25;               // T ~ r^(-3/4)
  float edge = smoothstep(R_IN, R_IN + 0.4, r) * (1.0 - smoothstep(R_OUT - 7.0, R_OUT, r));

  // Doppler relativístico: velocidade orbital v = sqrt(0.5 / r) (c = 1), tangente ao anel
  vec3 vdir = normalize(vec3(-p.z, 0.0, p.x));
  float v = sqrt(0.5 / r);
  float gamma = 1.0 / sqrt(1.0 - v * v);
  float g = 1.0 / (gamma * (1.0 + v * dot(vdir, rayDir)));
  g = mix(1.0, g, uDoppler);
  float boost = pow(g, 3.0);

  vec3 col = blackbody(temp * mix(1.0, g, 0.6)) * boost * streaks * rings * edge;
  float alpha = clamp(edge * (0.55 + 0.45 * streaks), 0.0, 0.95);
  return vec4(col * uDisk, alpha);
}

void main() {
  vec2 uv = (vUv - 0.5) * 2.0;
  uv.x *= uRes.x / uRes.y;
  vec3 dir = normalize(uCamFwd + uv.x * uFov * uCamRight + uv.y * uFov * uCamUp);

  vec3 p = uCamPos;
  vec3 v = dir;
  vec3 h = cross(p, v);
  float h2 = dot(h, h);

  vec3 col = vec3(0.0);
  float trans = 1.0;
  float glow = 0.0;
  float halo = 0.0;
  bool captured = false;

  for (int i = 0; i < 260; i++) {
    float r = length(p);
    if (r < 1.0) { captured = true; break; }
    if (r > 90.0 && dot(p, v) > 0.0) break;
    float dt = clamp(0.07 * r, 0.03, 3.0);
    // aceleração efetiva do fóton na métrica de Schwarzschild: a = -1.5 h² p / r^5
    vec3 acc = -1.5 * h2 * p / pow(r, 5.0);
    vec3 pn = p + v * dt + 0.5 * acc * dt * dt;
    v = normalize(v + acc * dt);
    glow += exp(-(r - 1.5) * (r - 1.5) * 6.0) * dt * 0.06;   // anel de fótons
    float rxz = length(p.xz);
    if (rxz > R_IN * 0.85 && rxz < R_OUT + 3.0) {            // halo do gás acima e abaixo do disco
      float hot = pow(R_IN / max(rxz, R_IN), 1.6);
      halo += trans * exp(-abs(p.y) * 1.8) * hot * dt * 0.05;
    }
    if (p.y * pn.y < 0.0) {
      vec3 hit = mix(p, pn, p.y / (p.y - pn.y));
      vec4 d = diskSample(hit, v);
      col += trans * d.rgb * d.a;
      trans *= 1.0 - d.a;
      if (trans < 0.02) break;
    }
    p = pn;
  }

  if (!captured) col += trans * sky(v);
  col += glow * vec3(1.0, 0.62, 0.3) * uDisk * 0.6;
  col += halo * vec3(1.0, 0.5, 0.18) * uDisk;
  // acabamento de câmera: tone mapping filmico, vinheta e grão (determinístico por quadro)
  col = aces(col * 1.1);
  vec2 q = vUv - 0.5;
  col *= 1.0 - smoothstep(0.32, 0.95, length(q * vec2(1.15, 0.85))) * 0.8;
  col += (hash12(gl_FragCoord.xy + uFrame * 17.31) - 0.5) * 0.045;
  col = pow(max(col, 0.0), vec3(0.95, 1.0, 1.04));       // leve grade frio nas sombras
  gl_FragColor = vec4(col, 1.0);
}
`;
