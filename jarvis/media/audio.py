"""Processamento de áudio: redução de ruído, normalização de loudness (padrão -14 LUFS das plataformas)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf


def loudness(path: str | Path) -> float:
    import pyloudnorm as pyln

    data, sr = sf.read(str(path))
    return float(pyln.Meter(sr).integrated_loudness(data))


def normalize(src: str | Path, dst: str | Path, target_lufs: float = -14.0, true_peak: float = -1.5) -> dict:
    """Normalização EBU R128 em duas passagens (filtro loudnorm do FFmpeg, com limitador de true peak)."""
    import json as _json
    import shutil
    import subprocess  # noqa: S404

    ff = shutil.which("ffmpeg") or "ffmpeg"
    filt = f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11"
    # nosemgrep: dangerous-subprocess-use-audit - lista de argumentos, sem shell, caminhos absolutos
    first = subprocess.run(  # noqa: S603
        [ff, "-hide_banner", "-i", str(Path(src).resolve()), "-af", filt + ":print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    m = _json.loads(first[first.rindex("{") : first.rindex("}") + 1])
    second = (
        f"{filt}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
        f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    # nosemgrep: dangerous-subprocess-use-audit - lista de argumentos, sem shell, caminhos absolutos
    subprocess.run(  # noqa: S603
        [
            ff,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(Path(src).resolve()),
            "-af",
            second,
            "-ar",
            "48000",
            str(Path(dst).resolve()),
        ],
        check=True,
    )
    return {"before_lufs": round(float(m["input_i"]), 2), "after_lufs": round(loudness(dst), 2)}


def denoise(src: str | Path, dst: str | Path, strength: float = 0.8) -> Path:
    import noisereduce as nr

    data, sr = sf.read(str(src))
    mono = data if data.ndim == 1 else data.mean(axis=1)
    sf.write(str(dst), nr.reduce_noise(y=mono, sr=sr, prop_decrease=strength), sr)
    return Path(dst)


def snr_estimate(path: str | Path) -> float:
    """Estimativa grosseira de SNR (dB): energia dos 10% quadros mais altos vs 10% mais baixos."""
    data, _ = sf.read(str(path))
    mono = data if data.ndim == 1 else data.mean(axis=1)
    frames = np.lib.stride_tricks.sliding_window_view(mono, 1024)[::512]
    rms = np.sqrt((frames**2).mean(axis=1)) + 1e-9
    rms.sort()
    k = max(1, len(rms) // 10)
    return float(20 * np.log10(rms[-k:].mean() / rms[:k].mean()))


def energy_curve(path: str | Path, hop_s: float = 0.5) -> tuple[np.ndarray, float]:
    import librosa

    y, sr = librosa.load(str(path), sr=16000, mono=True)
    hop = int(sr * hop_s)
    return librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0], hop_s
