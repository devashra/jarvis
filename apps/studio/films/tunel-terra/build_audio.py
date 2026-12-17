"""Trilha do short "Túnel pela Terra": música e efeitos sintetizados em código + narração Kokoro.
Gera mix_{pt,en}.wav (5,0 s, -14 LUFS) e words_{pt,en}.json com tempos por palavra (faster-whisper)
refinados pelos ataques detectados pelo librosa.
"""
import json
import re
import subprocess
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy import signal

A = Path("/home/user/film/audio")
SR = 48000
DUR = 5.0
N = int(SR * DUR)
LEAD = 0.15
rng = np.random.default_rng(3)
t = np.arange(N) / SR

FALL0, FALL1 = 34 / 30, 132 / 30  # janela da queda no 3D
OPEN0 = 22 / 30


def env(a, d, s=None):
    e = np.zeros(N)
    i0, i1 = int(a * SR), int(min(DUR, d) * SR)
    e[i0:i1] = 1
    return e


def adsr(start, attack, decay):
    x = t - start
    e = np.where(x < 0, 0, np.where(x < attack, x / attack, np.exp(-(x - attack) / decay)))
    return e


def bandnoise(lo, hi):
    b, a = signal.butter(2, [lo / (SR / 2), hi / (SR / 2)], "band")
    return signal.lfilter(b, a, rng.standard_normal(N))


# --- música: pad em Ré menor com sub e pulso; sobe tensão até a saída, resolve no impacto ---
def saw(f):
    ph = np.cumsum(f / SR)
    return 2 * (ph % 1) - 1


chord = [73.42, 110.0, 146.83, 174.61, 220.0]  # D2 A2 D3 F3 A3
pad = sum(saw(np.full(N, f) * (1 + 0.003 * k)) for k, f in enumerate(chord)) / len(chord)
cut = 600 + 2600 * np.clip((t - 0.5) / (FALL1 - 0.5), 0, 1) ** 2
# filtro passa-baixa variável (em blocos)
pad_f = np.zeros(N)
zi = None
blk = 480
for i in range(0, N, blk):
    b, a = signal.butter(2, min(cut[i], 20000) / (SR / 2))
    if zi is None:
        zi = signal.lfilter_zi(b, a) * 0
    pad_f[i:i + blk], zi = signal.lfilter(b, a, pad[i:i + blk], zi=zi)
pad_f *= np.clip(t / 0.4, 0, 1) * np.where(t > FALL1, np.exp(-(t - FALL1) / 0.5) * 0.6 + 0.4, 1)
sub = np.sin(2 * np.pi * 36.7 * t) * 0.6 * np.clip(t / 0.3, 0, 1)
# pulso de bumbo acelerando durante a queda
kicks = []
k = 0.25
while k < FALL1:
    kicks.append(k)
    k += 0.48 if k < FALL0 else max(0.12, 0.48 - 0.36 * (k - FALL0) / (FALL1 - FALL0))
kick = np.zeros(N)
for k0 in kicks:
    x = t - k0
    m = (x >= 0) & (x < 0.25)
    kick[m] += np.sin(2 * np.pi * (45 + 90 * np.exp(-x[m] * 30)) * x[m]) * np.exp(-x[m] * 14)
music = 0.32 * pad_f + 0.22 * sub + 0.55 * kick

# --- efeitos ---
# whoosh da cunha abrindo
wh = bandnoise(300, 6000) * adsr(OPEN0, 0.22, 0.25) * 0.5
# queda da bolinha no começo (assobio descendente)
x = t - 0.2
whistle = np.sin(2 * np.pi * np.cumsum(np.clip(1900 - 900 * x, 500, 2000)) / SR) * np.clip(x / 0.1, 0, 1) * np.exp(-np.clip(x, 0, None) / 0.35) * (x > 0) * 0.12
# ronco do interior: mais forte perto do centro (tempo médio da queda)
mid = (FALL0 + FALL1) / 2
rumble = bandnoise(30, 180) * np.exp(-((t - mid) / 0.9) ** 2) * 0.9
# impacto na saída + brilho
boom = np.sin(2 * np.pi * (40 + 120 * np.exp(-(t - FALL1).clip(0) * 18)) * (t - FALL1).clip(0)) * adsr(FALL1, 0.005, 0.45) * 0.9
shine = sum(np.sin(2 * np.pi * f * t) for f in (1174.66, 1760.0, 2349.3)) / 3 * adsr(FALL1 + 0.02, 0.01, 0.6) * 0.18
# riser antes da saída
riser = bandnoise(2000, 9000) * np.clip((t - (FALL1 - 1.1)) / 1.1, 0, 1) ** 3 * (t < FALL1) * 0.35
# tique do contador
ticks = np.zeros(N)
for i in range(38):
    tk = FALL0 + (FALL1 - FALL0) * (1 - np.cos(np.pi * (i + 1) / 38)) / 2 * 0.98
    x = t - tk
    m = (x >= 0) & (x < 0.02)
    ticks[m] += np.sin(2 * np.pi * 3200 * x[m]) * np.exp(-x[m] * 300) * 0.12

sfx = wh + whistle + rumble + boom + shine + riser + ticks
bed = music + sfx
bed /= np.max(np.abs(bed)) + 1e-9


def words_for(name, lang, text, wav):
    asr = json.load(open(A / "asr.json"))[name]["captions"]
    script = re.findall(r"\S+", text)
    assert len(script) == len(asr), (len(script), len(asr))
    y, sr = librosa.load(str(wav), sr=22050)
    onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=True)
    out = []
    for s, w in zip(script, asr, strict=True):
        st = w["startMs"] / 1000
        # encaixa no ataque mais próximo (até 60 ms) para a legenda entrar junto com a sílaba
        if len(onsets):
            o = onsets[np.argmin(np.abs(onsets - st))]
            if abs(o - st) < 0.06:
                st = float(o)
        out.append({"text": s, "start": round(st + LEAD, 3), "end": round(w["endMs"] / 1000 + LEAD, 3)})
    return out


TEXT = {
    "pt": ("pt", "Pule num túnel que atravessa a Terra, e você sai do outro lado em 38 minutos."),
    "en": ("en", "Jump into a tunnel through the Earth, and you'd pop out the other side in 38 minutes."),
}
for lang, (name, text) in TEXT.items():
    v, sr = sf.read(A / f"{name}.wav", dtype="float32")
    v = signal.resample_poly(v, SR, sr)
    voice = np.zeros(N)
    i0 = int(LEAD * SR)
    voice[i0:i0 + len(v)] = v[: N - i0]
    # ducking: música abaixa onde há voz (envelope do librosa)
    rms = librosa.feature.rms(y=voice.astype(np.float32), frame_length=2048, hop_length=480)[0]
    renv = np.interp(np.arange(N), np.arange(len(rms)) * 480, rms)
    renv = signal.filtfilt(*signal.butter(1, 6 / (SR / 2)), renv)
    duck = 1 - 0.45 * np.clip(renv / (renv.max() + 1e-9) * 2, 0, 1)
    mix = voice / (np.abs(voice).max() + 1e-9) * 0.9 + bed * 0.33 * duck
    fade = np.clip((DUR - t) / 0.12, 0, 1)
    mix *= fade
    raw = A / f"raw_{lang}.wav"
    sf.write(raw, np.stack([mix, mix], 1).astype(np.float32), SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=7", "-ar", str(SR), str(A / f"mix_{lang}.wav")], check=True)
    words = words_for(name, lang, text, A / f"{name}.wav")
    json.dump({"lang": lang, "words": words, "fallStart": FALL0, "fallEnd": FALL1}, open(A / f"words_{lang}.json", "w"), ensure_ascii=False, indent=1)
    print(lang, words[-1])
