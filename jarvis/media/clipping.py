"""Seleção automática de cortes: combina cenas + energia de áudio + presença de fala.

Pontua cada cena pela energia média do áudio (proxy de intensidade) e escolhe as melhores
até atingir a duração-alvo, preservando a ordem cronológica.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from jarvis.media import audio, ffmpeg, scenes


@dataclass
class Clip:
    start: float
    end: float
    score: float


def score_scenes(video: str | Path, workdir: Path) -> list[Clip]:
    workdir.mkdir(parents=True, exist_ok=True)
    wav = ffmpeg.extract_audio(video, workdir / "audio.wav")
    curve, hop = audio.energy_curve(wav)
    sc = scenes.detect(video) or [(0.0, ffmpeg.duration(video))]
    clips = []
    for s, e in sc:
        seg = curve[int(s / hop) : max(int(s / hop) + 1, int(e / hop))]
        clips.append(Clip(s, e, float(np.mean(seg)) if len(seg) else 0.0))
    return clips


def select(clips: list[Clip], target_s: float, min_len: float = 1.0) -> list[Clip]:
    chosen, total = [], 0.0
    for c in sorted((c for c in clips if c.end - c.start >= min_len), key=lambda c: -c.score):
        if total >= target_s:
            break
        chosen.append(c)
        total += c.end - c.start
    return sorted(chosen, key=lambda c: c.start)


def auto_edit(video: str | Path, out: str | Path, target_s: float = 30.0) -> dict:
    out = Path(out)
    work = out.parent / (out.stem + "_work")
    picked = select(score_scenes(video, work), target_s)
    parts = [ffmpeg.cut(video, work / f"part{i:03}.mp4", c.start, c.end) for i, c in enumerate(picked)]
    ffmpeg.concat(parts, out)
    return {"clips": [c.__dict__ for c in picked], "output": str(out), "duration": ffmpeg.duration(out)}
