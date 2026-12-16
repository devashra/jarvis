"""Servidor MCP próprio do JARVIS para mídia (FFmpeg/Whisper/áudio/cenas).

Substitui servidores MCP de FFmpeg de terceiros não auditados. Acesso restrito a JARVIS_MEDIA_ROOT
(padrão: pasta do projeto). Executar:  uv run python -m jarvis.mcp_servers.media_server
"""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from jarvis.config import ROOT

MEDIA_ROOT = Path(os.getenv("JARVIS_MEDIA_ROOT", str(ROOT))).resolve()
mcp = MCPServer("jarvis-media")


def _safe(path: str) -> Path:
    p = (MEDIA_ROOT / path).resolve()
    if not p.is_relative_to(MEDIA_ROOT):
        raise ValueError("caminho fora da pasta permitida")
    return p


@mcp.tool()
def probe_media(path: str) -> dict:
    """Retorna duração, resolução e codecs de um arquivo de mídia (ffprobe)."""
    from jarvis.media import ffmpeg

    info = ffmpeg.probe(_safe(path))
    return {
        "duration": float(info["format"]["duration"]),
        "streams": [
            {k: s.get(k) for k in ("codec_type", "codec_name", "width", "height", "sample_rate")}
            for s in info["streams"]
        ],
    }


@mcp.tool()
def detect_scenes(path: str, threshold: float = 27.0) -> list[list[float]]:
    """Detecta cortes de cena em um vídeo. Retorna pares [início, fim] em segundos."""
    from jarvis.media import scenes

    return [list(s) for s in scenes.detect(_safe(path), threshold)]


@mcp.tool()
def measure_loudness(path: str) -> float:
    """Mede a loudness integrada (LUFS) de um arquivo de áudio WAV."""
    from jarvis.media import audio

    return audio.loudness(_safe(path))


@mcp.tool()
def transcribe_audio(path: str, language: str = "pt") -> dict:
    """Transcreve áudio localmente (faster-whisper) com tempos por palavra."""
    from jarvis.media import transcribe

    r = transcribe.transcribe(_safe(path), language)
    return {"text": r["text"], "words": len(r["captions"]), "duration": r["duration"]}


if __name__ == "__main__":
    mcp.run(transport="stdio")
