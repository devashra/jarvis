"""Gera a trilha completa do filme "Buraco negro": narração Kokoro por linha, tempos por palavra,
música e efeitos sintetizados em código (sem amostras de terceiros) e mixagem final a -14 LUFS.

Uso (na raiz do repo): PYTHONPATH=. uv run python apps/studio/films/buraco-negro/build_audio.py
Saída: apps/studio/public/bn/{mix.wav,timeline.json}
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from jarvis.media.audio import normalize
from jarvis.media.transcribe import transcribe
from jarvis.media.tts import synthesize

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "public" / "bn"
WORK = HERE / ".work"
SR = 48000
rng = np.random.default_rng(7)


def load(path: Path) -> np.ndarray:
    data, sr = sf.read(path, dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if sr != SR:
        data = signal.resample_poly(data, SR, sr).astype(np.float32)
    return data


def trim(x: np.ndarray, thr: float = 0.01) -> np.ndarray:
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] - int(0.02 * SR))
    b = min(len(x), idx[-1] + int(0.06 * SR))
    return x[a:b]


def words_for(line_text: str, wav: Path) -> list[dict]:
    """Tempos por palavra do Whisper, com o texto trocado pelo roteiro quando a contagem bate."""
    res = transcribe(wav, language="pt")
    ws = res["captions"]
    script = re.findall(r"\S+", line_text)
    if len(ws) == len(script):
        return [{"text": s, "startMs": w["startMs"], "endMs": w["endMs"]} for s, w in zip(script, ws, strict=True)]
    # contagem diferente: distribui o roteiro proporcionalmente ao tamanho das palavras no intervalo falado
    start, end = (ws[0]["startMs"], ws[-1]["endMs"]) if ws else (0, int(len(load(wav)) / SR * 1000))
    weights = np.array([len(s) + 2 for s in script], dtype=float)
    edges = start + np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * (end - start)
    return [{"text": s, "startMs": int(edges[i]), "endMs": int(edges[i + 1])} for i, s in enumerate(script)]


# ---------- síntese ----------


def env_adsr(n: int, a: float, r: float) -> np.ndarray:
    e = np.ones(n, dtype=np.float32)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def pad(total: float, sections: list[tuple[float, float, list[float], float]]) -> np.ndarray:
    """Pad de cordas sintéticas: ondas dente-de-serra desafinadas e filtradas, acorde por seção."""
    out = np.zeros(int(total * SR), dtype=np.float32)
    for t0, t1, freqs, gain in sections:
        n = int((t1 - t0) * SR)
        t = np.arange(n) / SR
        chunk = np.zeros(n, dtype=np.float32)
        for f in freqs:
            for det in (-0.12, 0.0, 0.11):
                ph = rng.uniform(0, 2 * np.pi)
                chunk += signal.sawtooth(2 * np.pi * f * (1 + det / 100) * t + ph).astype(np.float32)
        b, a = signal.butter(2, 900 / (SR / 2))
        chunk = signal.lfilter(b, a, chunk).astype(np.float32)
        chunk *= env_adsr(n, 1.2, 1.5) * gain / (len(freqs) * 3)
        s = int(t0 * SR)
        out[s : s + n] += chunk[: len(out) - s]
    return out


def sub_drone(total: float, f: float = 36.7) -> np.ndarray:
    t = np.arange(int(total * SR)) / SR
    lfo = 0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t)
    return (0.35 * np.sin(2 * np.pi * f * t) * lfo + 0.12 * np.sin(2 * np.pi * f * 2.01 * t)).astype(np.float32)


def boom(dur: float = 2.8) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 30 + 70 * np.exp(-t * 9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 1.6)
    noise = rng.standard_normal(n) * np.exp(-t * 18) * 0.25
    b, a = signal.butter(2, 400 / (SR / 2))
    return (body + signal.lfilter(b, a, noise)).astype(np.float32) * 0.9


def riser(dur: float = 2.2) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    hop = 2048
    for i in range(0, n, hop):  # filtro passa-banda que sobe
        fc = 300 + 5000 * (i / n) ** 2
        b, a = signal.butter(2, [fc * 0.7 / (SR / 2), min(fc * 1.4, SR / 2 - 100) / (SR / 2)], btype="band")
        out[i : i + hop] = signal.lfilter(b, a, x[i : i + hop])
    return out * (t / dur) ** 2.5 * 0.5


def tick(f: float = 2400) -> np.ndarray:
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 160) * 0.35).astype(np.float32)


def shimmer(dur: float = 3.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, dtype=np.float32)
    for k, f in enumerate([1318.5, 1760.0, 2093.0, 2637.0]):
        d = k * 0.09
        y += (np.sin(2 * np.pi * f * (t - d)) * np.exp(-np.clip(t - d, 0, None) * 2.2) * (t > d)).astype(np.float32)
    return y * 0.06


def place(buf: np.ndarray, clip: np.ndarray, at: float, gain: float = 1.0) -> None:
    s = int(at * SR)
    if s >= len(buf):
        return
    e = min(len(buf), s + len(clip))
    buf[s:e] += clip[: e - s] * gain


def main() -> None:
    cfg = json.loads((HERE / "script.json").read_text())
    WORK.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    t = cfg["lead_s"]
    vo_parts: list[tuple[float, np.ndarray]] = []
    lines = []
    for line in cfg["lines"]:
        raw = WORK / f"{line['id']}.wav"
        synthesize(line["text"], raw, voice=cfg["voice"], speed=cfg["speed"])
        x = trim(load(raw))
        clean = WORK / f"{line['id']}_trim.wav"
        sf.write(clean, x, SR)
        words = words_for(line["text"], clean)
        dur = len(x) / SR
        lines.append(
            {
                "id": line["id"],
                "text": line["text"],
                "start": round(t, 3),
                "end": round(t + dur, 3),
                "words": [
                    {
                        "text": w["text"],
                        "start": round(t + w["startMs"] / 1000, 3),
                        "end": round(t + w["endMs"] / 1000, 3),
                    }
                    for w in words
                ],
            }
        )
        vo_parts.append((t, x))
        t += dur + line["gap_after"]
    total = round(t + 0.4, 3)

    n = int(total * SR)
    vo = np.zeros(n, dtype=np.float32)
    for at, x in vo_parts:
        place(vo, x, at)

    L = {ln["id"]: ln for ln in lines}
    reveal = L["l3"]["start"] - 0.15
    beaming = L["l5"]["start"]
    lens = L["l6"]["start"]
    finale = L["l8"]["start"]

    # música: Ré menor suspenso, abre no reveal e recolhe no final
    D2, A2, F3, A3, C4, D4, E4, Bb2 = 73.42, 110.0, 174.61, 220.0, 261.63, 293.66, 329.63, 116.54
    music = pad(
        total,
        [
            (0.0, reveal + 0.3, [D2, A2, E4], 0.55),
            (reveal - 0.2, lens + 0.3, [D2, A2, F3, C4, E4], 0.9),
            (lens - 0.2, finale + 0.3, [Bb2, F3, A3, D4], 0.85),
            (finale - 0.2, total, [D2, A2, F3, A3, E4], 0.7),
        ],
    )
    music += sub_drone(total) * np.clip((np.arange(n) / SR - reveal + 1) / 1.5, 0.15, 1.0).astype(np.float32)

    sfx = np.zeros(n, dtype=np.float32)
    # relógio que desacelera durante o gancho (tempo mais lento)
    tt, gap = 0.25, 0.42
    while tt < reveal - 1.6:
        place(sfx, tick(2400 if int(tt / gap) % 2 == 0 else 1900), tt, 0.9)
        tt += gap
        gap *= 1.09
    place(sfx, riser(2.2), reveal - 2.2, 0.9)
    place(sfx, boom(), reveal, 1.0)
    place(sfx, shimmer(), beaming + 0.2, 1.0)
    place(sfx, riser(1.2), lens - 1.2, 0.45)
    place(sfx, boom(2.0), lens, 0.45)
    place(sfx, boom(3.2), finale + 0.05, 0.7)
    place(sfx, shimmer(3.5), finale + 1.2, 0.8)

    # duck da música sob a voz
    voice_env = np.abs(signal.hilbert(vo)) if n < 3_000_000 else np.abs(vo)
    b, a = signal.butter(1, 4 / (SR / 2))
    voice_env = signal.filtfilt(b, a, voice_env)
    duck = 1.0 - 0.45 * np.clip(voice_env / (voice_env.max() + 1e-9) * 3, 0, 1)

    fade = np.ones(n, dtype=np.float32)
    fade[: int(0.4 * SR)] = np.linspace(0, 1, int(0.4 * SR))
    fade[-int(1.2 * SR) :] = np.linspace(1, 0, int(1.2 * SR)) ** 1.5
    mix = (vo * 1.0 + music * 0.32 * duck + sfx * 0.55) * fade
    mix /= max(1.0, float(np.abs(mix).max()) / 0.95)
    stereo = np.stack([mix, mix], axis=1)
    pre = WORK / "mix_pre.wav"
    sf.write(pre, stereo, SR)
    stats = normalize(pre, OUT / "mix.wav", target_lufs=-14.0)

    timeline = {
        "fps": 30,
        "duration": total,
        "cues": {"reveal": reveal, "beaming": beaming, "lens": lens, "finale": finale},
        "lines": lines,
        "loudness": stats,
    }
    (OUT / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2))
    print(json.dumps({"duration": total, "cues": timeline["cues"], "loudness": stats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
