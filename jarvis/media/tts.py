"""Narração local e gratuita com Kokoro (ONNX, CPU). Vozes pt-BR: pf_dora, pm_alex, pm_santa."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import soundfile as sf

from jarvis.config import settings


@lru_cache(maxsize=1)
def _engine():
    from kokoro_onnx import Kokoro

    d = settings.models_dir / "kokoro"
    return Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))


def synthesize(text: str, out: str | Path, voice: str | None = None, speed: float = 1.0) -> Path:
    samples, sr = _engine().create(text, voice=voice or settings.tts_voice, speed=speed, lang="pt-br")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, samples, sr)
    return out
