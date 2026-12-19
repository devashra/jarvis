"""Fixtures dos testes operacionais. Tudo aqui é material de TESTE, gerado com ffmpeg (cores e tons)."""

from __future__ import annotations

import shutil
import subprocess  # noqa: S404
from pathlib import Path

import pytest

from jarvis.ops.state import TaskStore

FFMPEG = shutil.which("ffmpeg")
needs_ffmpeg = pytest.mark.skipif(not FFMPEG, reason="ffmpeg ausente")


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    h = tmp_path / "_JARVIS"
    monkeypatch.setenv("JARVIS_HOME", str(h))
    return h


@pytest.fixture
def store(home) -> TaskStore:
    return TaskStore()


def make_video(path: Path, seconds: float, w: int = 1080, h: int = 1920, audio: bool = True, fps: int = 30,
               color: str = "navy") -> Path:
    """Vídeo sintético de TESTE (fundo de cor + tom). Usa codificação ultrarrápida."""
    path.parent.mkdir(parents=True, exist_ok=True)
    args = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
            f"color=c={color}:s={w // 8 * 2}x{h // 8 * 2}:r={fps}:d={seconds}"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=f=440:d={seconds}"]
    args += ["-vf", f"scale={w}:{h}", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "40",
             "-frames:v", str(round(seconds * fps))]
    if audio:
        args += ["-c:a", "aac", "-b:a", "32k", "-shortest"]
    subprocess.run([*args, str(path)], check=True)  # noqa: S603
    return path
