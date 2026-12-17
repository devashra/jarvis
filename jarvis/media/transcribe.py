"""Transcrição local com faster-whisper (CPU int8) e geração de legendas palavra por palavra.

A saída `captions` segue o formato `Caption` do pacote @remotion/captions
(text, startMs, endMs, timestampMs, confidence), pronto para legendas animadas.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from jarvis.config import settings


@dataclass
class Caption:
    text: str
    startMs: int  # noqa: N815 - formato do Remotion
    endMs: int  # noqa: N815
    timestampMs: int | None  # noqa: N815
    confidence: float | None


@lru_cache(maxsize=2)
def _model(name: str):
    from faster_whisper import WhisperModel

    return WhisperModel(str(settings.models_dir / name), device="cpu", compute_type="int8")


def transcribe(audio: str | Path, language: str | None = "pt") -> dict:
    # Decodifica com librosa (via soundfile/ffmpeg) para não depender da API do PyAV,
    # que mudou em versões recentes e quebra o decode_audio do faster-whisper 1.2.1.
    import tempfile

    import librosa
    import soundfile as sf

    try:
        samples, _ = librosa.load(str(audio), sr=16000, mono=True)
    except sf.LibsndfileError:
        # contêineres de vídeo (MP4, MOV, MKV): extrai a trilha com FFmpeg antes
        from jarvis.media.ffmpeg import extract_audio

        with tempfile.TemporaryDirectory() as tmp:
            wav = extract_audio(audio, Path(tmp) / "audio.wav")
            samples, _ = librosa.load(str(wav), sr=16000, mono=True)
    segments, info = _model(settings.whisper_model).transcribe(
        samples, language=language, word_timestamps=True, vad_filter=True
    )
    captions: list[Caption] = []
    text_parts: list[str] = []
    for seg in segments:
        text_parts.append(seg.text.strip())
        for w in seg.words or []:
            s, e = int(w.start * 1000), int(w.end * 1000)
            captions.append(Caption(" " + w.word.strip(), s, e, (s + e) // 2, round(float(w.probability), 3)))
    return {
        "language": info.language,
        "duration": info.duration,
        "text": " ".join(text_parts),
        "captions": [asdict(c) for c in captions],
    }


def to_srt(captions: list[dict], words_per_line: int = 6) -> str:
    def ts(ms: int) -> str:
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    out = []
    for i in range(0, len(captions), words_per_line):
        chunk = captions[i : i + words_per_line]
        text = "".join(c["text"] for c in chunk).strip()
        out.append(f"{i // words_per_line + 1}\n{ts(chunk[0]['startMs'])} --> {ts(chunk[-1]['endMs'])}\n{text}\n")
    return "\n".join(out)


def save(result: dict, json_path: str | Path) -> Path:
    p = Path(json_path)
    p.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    p.with_suffix(".srt").write_text(to_srt(result["captions"]))
    return p
