"""Wrappers seguros (sem shell) para FFmpeg/FFprobe."""

from __future__ import annotations

import json
import shutil
import subprocess  # noqa: S404 - chamadas com lista de argumentos, sem shell
from pathlib import Path


def _bin(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"{name} não encontrado no PATH")
    return path


def p(path: str | Path) -> str:
    """Caminho absoluto: impede que um nome de arquivo iniciado por '-' seja lido como opção do FFmpeg."""
    return str(Path(path).resolve())


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    # nosemgrep: dangerous-subprocess-use-audit - lista de argumentos, sem shell, binário resolvido pelo PATH
    return subprocess.run(  # noqa: S603
        [_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *args],
        check=True,
        capture_output=True,
        text=True,
    )


def probe(path: str | Path) -> dict:
    # nosemgrep: dangerous-subprocess-use-audit - lista de argumentos, sem shell
    out = subprocess.run(  # noqa: S603
        [_bin("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", p(path)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return json.loads(out)


def duration(path: str | Path) -> float:
    return float(probe(path)["format"]["duration"])


def cut(src: str | Path, dst: str | Path, start: float, end: float) -> Path:
    run(
        [
            "-ss",
            f"{start:.3f}",
            "-to",
            f"{end:.3f}",
            "-i",
            p(src),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-c:a",
            "aac",
            p(dst),
        ]
    )
    return Path(dst)


def concat(parts: list[Path], dst: str | Path) -> Path:
    lst = Path(dst).with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    run(["-f", "concat", "-safe", "0", "-i", p(lst), "-c", "copy", p(dst)])
    lst.unlink()
    return Path(dst)


def extract_audio(src: str | Path, dst: str | Path, sr: int = 16000) -> Path:
    run(["-i", p(src), "-vn", "-ac", "1", "-ar", str(sr), p(dst)])
    return Path(dst)


def mux_audio(video: str | Path, audio: str | Path, dst: str | Path) -> Path:
    run(
        [
            "-i",
            p(video),
            "-i",
            p(audio),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            p(dst),
        ]
    )
    return Path(dst)
