"""Trilha, efeitos e mixagem da "Casa secreta" (tudo sintetizado por código; só a voz vem do Kokoro).
Uso: python build_audio.py <pasta do projeto>  ->  audio/mix.wav (48 kHz estéreo, antes do loudnorm)
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

P = Path(sys.argv[1])
SR = 48000
TLN = json.loads((P / 'timeline.json').read_text())
EV = json.loads((P / 'sfx_events.json').read_text())
TL = EV['TL']
DUR = TL['credits']                 # sem tela de créditos: termina logo após o "PARTE 2?"
N = int(DUR * SR)
rng = np.random.default_rng(7)


def buf():
    return np.zeros(N, dtype=np.float64)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype='band', fs=SR, output='sos'), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype='low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype='high', fs=SR, output='sos'), x)


def put(dst, x, t, g=1.0):
    i = int(t * SR)
    if i >= N or i + len(x) <= 0:
        return
    if i < 0:
        x, i = x[-i:], 0
    x = x[:N - i]
    dst[i:i + len(x)] += x * g


def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def tone(f, dur, kind='sine', ph=0):
    t = np.arange(int(dur * SR)) / SR
    if kind == 'sine':
        return np.sin(2 * np.pi * f * t + ph)
    if kind == 'tri':
        return 2 / np.pi * np.arcsin(np.sin(2 * np.pi * f * t))
    if kind == 'saw':
        return 2 * ((f * t) % 1) - 1
    if kind == 'sq':
        return np.sign(np.sin(2 * np.pi * f * t)) * 0.6


# ------------------------------------------------------------------ voz
voice = buf()
for L in TLN['lines']:
    a, sr = sf.read(P / 'audio' / f"l{L['i']:02d}.wav", dtype='float64')
    a = resample_poly(a, SR, sr)
    put(voice, a, L['start'])
vmask = np.abs(voice) > 1e-3
# envelope de ducking (suavizado)
k = int(0.25 * SR)
duck = np.convolve(vmask.astype(float), np.ones(k) / k, mode='same')
duck = np.clip(duck * 3, 0, 1)
# ducking rápido para efeitos e ambiente (regra: nada por cima da narração)
k2 = int(0.06 * SR)
voice_on = np.convolve(vmask.astype(float), np.ones(int(0.35 * SR)), mode='same') > 0
duck_fx = np.convolve(voice_on.astype(float), np.ones(k2) / k2, mode='same')

# ------------------------------------------------------------------ efeitos
sfx = buf()


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def place_sfx(pitch=1.0):
    n = int(0.09 * SR)
    x = bp(noise(0.09), 500 * pitch, 2200 * pitch) * env(n, 0.001, 0.018) * 1.4
    x += tone(115 * pitch, 0.09) * env(n, 0.001, 0.03) * 0.9
    return x


def break_sfx(pitch=1.0):
    n = int(0.16 * SR)
    grit = (rng.random(n) > 0.55).astype(float)
    x = bp(noise(0.16) * grit, 350 * pitch, 2600 * pitch) * env(n, 0.001, 0.05) * 1.6
    x += tone(90 * pitch, 0.16) * env(n, 0.001, 0.04) * 0.6
    return x


def step_sfx(heavy=False, muffled=False):
    d = 0.14 if not heavy else 0.22
    n = int(d * SR)
    x = lp(noise(d), 900 if not heavy else 380) * env(n, 0.002, 0.03 if not heavy else 0.06) * (0.9 if not heavy else 2.0)
    if heavy:
        x += tone(55, d) * env(n, 0.001, 0.07) * 1.4
    if muffled:
        x = lp(x, 220) * 1.6
    return x


def whoosh(d=0.45, up=True):
    n = int(d * SR)
    x = noise(d)
    out = np.zeros(n)
    seg = 8
    for s in range(seg):
        a, b = s * n // seg, (s + 1) * n // seg
        f = 300 + (3500 if up else 1500) * (s / seg if up else 1 - s / seg)
        out[a:b] = bp(x, f * 0.6, f * 1.4)[a:b]
    shape = np.sin(np.linspace(0, np.pi, n)) ** 2
    return out * shape * 1.3


def boom(d=1.6, f=48):
    n = int(d * SR)
    t = np.arange(n) / SR
    fr = f * (1 + 1.5 * np.exp(-t * 18))
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.5)
    x += lp(noise(d), 300) * np.exp(-t / 0.15) * 0.6
    return x * 1.2


def pop(f=620):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f + 600 * t / 0.12) * t) * env(n, 0.001, 0.035) * 0.7


def creak(d=0.5, f0=170):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.25 * np.sin(2 * np.pi * 3.2 * t)) * (1 + 0.4 * t)
    x = 2 * ((np.cumsum(f) / SR) % 1) - 1
    x = bp(x * (0.5 + 0.5 * (rng.random(n) > 0.3)), 200, 2400)
    return x * np.sin(np.linspace(0, np.pi, n)) * 0.5


# blocos colocados e quebrados
for i, (t, kind) in enumerate(EV['place']):
    put(sfx, place_sfx(0.85 + 0.3 * rng.random()), t + 0.2, 0.55)
for i, (t, kind) in enumerate(EV['brk']):
    if i % 2 and TL['carve'][0] <= t <= TL['carve'][1]:
        continue                                       # a sala é escavada rápido: metade dos sons basta
    put(sfx, break_sfx(0.8 + 0.4 * rng.random()), t, 0.5)
put(sfx, break_sfx(1.0), TL['dig'][0], 0.6)
for t in EV['flowers']:
    put(sfx, pop(560 + 300 * rng.random()), t + 0.1, 0.5)
for t in EV['props']:
    put(sfx, place_sfx(0.6), t + 0.2, 0.9)
put(sfx, place_sfx(0.7), TL['cover'] + 0.2, 0.8)
for t in EV['torches']:
    put(sfx, lp(noise(0.5), 1200) * env(int(0.5 * SR), 0.02, 0.15) * 0.8, t, 0.7)
# alçapão
put(sfx, creak(0.55, 160), TL['hatchOpen'][0], 0.9)
put(sfx, creak(0.45, 140), TL['hatchClose'][0], 0.8)
put(sfx, place_sfx(0.55), TL['hatchClose'][1] - 0.05, 1.2)
# passos do jogador (superfície)
for a, b in [(1.1, 4.6), (21.0, 21.4), (25.3, 27.6), (51.9, 56.6), (57.5, 61.6)]:
    t = a
    while t < b:
        put(sfx, step_sfx(), t, 0.35)
        t += 0.32
# passos do estranho: abafados (ouvidos da sala) e depois na superfície
t = TL['steps1'][0]
while t < TL['steps1'][1]:
    put(sfx, step_sfx(heavy=True, muffled=True), t, 1.0)
    t += 0.55
t = TL['stranger'][0]
while t < TL['stranger'][1]:
    put(sfx, step_sfx(heavy=True), t, 0.9)
    t += 0.5
# transições
for ft in [1.1, 30.35, 44.2, 57.4, 66.6, 71.7, 77.3]:
    put(sfx, whoosh(0.45), ft - 0.3, 0.55)
put(sfx, boom(1.8, 44), 1.1, 0.9)
put(sfx, boom(1.6, 40), 77.3, 0.8)
put(sfx, boom(2.4, 36), TL['part2'], 1.0)
put(sfx, whoosh(1.2, up=True), TL['part2'] - 1.0, 0.5)
# batidas do coração (sincronizadas com a vinheta vermelha)
hb = buf()
t = 71.7 + 0.425 - 0.06
while t < 77.3:
    for dt, g in [(0, 1.0), (0.18, 0.7)]:
        n = int(0.16 * SR)
        put(hb, tone(52, 0.16) * env(n, 0.003, 0.05) + lp(noise(0.16), 120) * env(n, 0.002, 0.03) * 0.5, t + dt, g)
    t += 0.85
sfx += hb * 1.3

# ------------------------------------------------------------------ ambiente
amb = buf()
wind = lp(rng.standard_normal(N), 400)
wind *= 0.5 + 0.5 * np.sin(2 * np.pi * np.arange(N) / SR / 7.0)
amb += wind * 0.05
tt = np.arange(N) / SR
day = np.clip((55.7 - tt) / 1.5, 0, 1) * (tt > 1.1)
night = np.clip((tt - 56.0) / 1.5, 0, 1)
night[tt < 1.1] = 1
# pássaros (dia)
t = 1.4
while t < 55:
    f = 2600 + 1800 * rng.random()
    d = 0.06 + 0.06 * rng.random()
    n = int(d * SR)
    chirp = np.sin(2 * np.pi * (f + 1500 * np.arange(n) / n) * np.arange(n) / SR) * np.sin(np.linspace(0, np.pi, n))
    for r in range(1 + int(rng.random() * 3)):
        put(amb, chirp * 0.05, t + r * (d + 0.04))
    t += 0.9 + rng.random() * 2.2
# grilos (noite)
cr = np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 28 * tt) > 0.3) * (np.sin(2 * np.pi * 0.9 * tt) > 0)
amb += cr * 0.018 * night
amb *= np.where((tt > 71.7) & (tt < 77.3), 0.25, 1.0)    # o silêncio
amb[tt < 1.1] *= 0.5

# ------------------------------------------------------------------ música
mus = buf()
BPM = 96
beat = 60 / BPM
notes = {'C': 261.63, 'D': 293.66, 'E': 329.63, 'F': 349.23, 'G': 392.0, 'A': 440.0, 'B': 493.88}


def nf(name, octv=0):
    return notes[name] * (2 ** octv)


def pluck(f, d=0.5, g=0.25):
    n = int(d * SR)
    x = tone(f, d, 'tri') * 0.7 + tone(2 * f, d, 'sine') * 0.2
    return lp(x, 3000) * env(n, 0.003, 0.18) * g


def pad(freqs, d, g=0.1):
    n = int(d * SR)
    x = sum(tone(f * (1 + det), d, 'saw') for f in freqs for det in (-0.004, 0.004))
    x = lp(x, 900)
    a = np.minimum(1, np.arange(n) / (0.4 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.5 * SR))
    return x * a * g / len(freqs)


# dia: C - Am - F - G, arpejo
prog = [['C', 'E', 'G'], ['A', 'C', 'E'], ['F', 'A', 'C'], ['G', 'B', 'D']]
bass = ['C', 'A', 'F', 'G']
t, bar = 1.1, 0
while t < 55.2:
    ch = prog[bar % 4]
    put(mus, pad([nf(n, -1) for n in ch], 4 * beat + 0.4, 0.22), t)
    put(mus, pluck(nf(bass[bar % 4], -2), 1.0, 0.35), t)
    put(mus, pluck(nf(bass[bar % 4], -2), 1.0, 0.25), t + 2 * beat)
    seq = [ch[0], ch[1], ch[2], ch[1], ch[0], ch[2], ch[1], ch[2]]
    for i, n in enumerate(seq):
        oc = 0 if i % 4 != 3 else 1
        put(mus, pluck(nf(n, oc), 0.45, 0.16), t + i * beat / 2)
    t += 4 * beat
    bar += 1
# fade do dia
mus *= np.clip((56.3 - tt) / 1.2, 0, 1)
# noite: drone em lá menor e pulsos graves
nm = buf()
put(nm, pad([110, 130.81, 164.81], 71.7 - 55.7 + 0.5, 0.35), 55.7)
t = 62.0
while t < 71.7:
    put(nm, tone(55, 0.6) * env(int(0.6 * SR), 0.01, 0.25) * 0.35, t)
    t += 1.1
put(nm, pad([116.54, 110 * 2, 155.56], 9.0, 0.22), 62.6)               # dissonância crescente
put(nm, pad([55, 58.27], 5.6, 0.25), 71.7)                             # quase silêncio
put(nm, pad([110, 116.54, 164.81], 5.5, 0.45), 77.3)                   # revelação
put(nm, pad([110, 130.81, 164.81, 220], 5.0, 0.3), TL['credits'] - 1.0)
nm *= 0.5
nm[(tt > 73.0) & (tt < 77.25)] *= 0.35
mus += nm
# gancho: drone + subida
put(mus, pad([55, 82.4, 110], 1.2, 0.5), 0)
mus *= 1 - 0.85 * np.maximum(duck, duck_fx)
mus *= np.clip((DUR - tt) / 1.2, 0, 1)

sfx *= 1 - 0.95 * duck_fx                     # efeitos ~20 dB abaixo enquanto há fala
amb *= 1 - 0.75 * duck_fx
fade = np.clip((DUR - tt) / 0.35, 0, 1)
mix = (voice * 1.0 + sfx * 0.55 + amb * 1.0 + mus * 0.55) * fade
bed = (sfx * 0.55 + amb + mus * 0.55)
for L in TLN['lines']:
    a, b = int(L['start'] * SR), int(L['end'] * SR)
    rv = np.sqrt(np.mean(voice[a:b] ** 2)); rb = np.sqrt(np.mean(bed[a:b] ** 2))
    rs = [20*np.log10(np.sqrt(np.mean(x[a:b]**2))+1e-9) for x in (sfx*0.55, amb, mus*0.55)]
    print(f"[sfx {rs[0]:.0f} amb {rs[1]:.0f} mus {rs[2]:.0f}] fala {L['i']:2d}: voz {20*np.log10(rv+1e-9):6.1f} dB, fundo {20*np.log10(rb+1e-9):6.1f} dB, margem {20*np.log10((rv+1e-9)/(rb+1e-9)):5.1f} dB")
mix = np.tanh(mix * 0.9) / 0.9
st = np.stack([mix, mix], axis=1)
# um pouco de largura estéreo no ambiente
st[:, 0] += amb * 0.15
st[:, 1] -= amb * 0.15
st /= max(1e-9, np.max(np.abs(st))) / 0.9
sf.write(P / 'audio' / 'mix.wav', st.astype(np.float32), SR)
print('mix ok', round(DUR, 2), 's')
