"""Validação de mídia com ffprobe (sem decodificar o vídeo inteiro) e impressão digital rápida.

Usado pelo recebimento de brutos (Content Acquisition) e pela auditoria das entregas (QA).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess  # noqa: S404 - lista de argumentos, sem shell
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path

CHUNK = 4 * 1024 * 1024


def fingerprint(path: Path) -> str:
    """Impressão digital estável e barata: tamanho + 4 MB do início + 4 MB do fim (sha256).
    Serve para cache e deduplicação; não é um hash criptográfico do arquivo inteiro."""
    size = path.stat().st_size
    h = hashlib.sha256(str(size).encode())
    with open(path, "rb") as f:
        h.update(f.read(CHUNK))
        if size > 2 * CHUNK:
            f.seek(-CHUNK, 2)
            h.update(f.read(CHUNK))
    return h.hexdigest()[:32]


@dataclass
class MediaInfo:
    path: str
    ok: bool
    erro: str = ""
    duracao_s: float = 0.0
    duracao_video_s: float = 0.0
    largura: int = 0
    altura: int = 0
    fps: float = 0.0
    tem_video: bool = False
    tem_audio: bool = False
    codec_video: str = ""

    @property
    def proporcao(self) -> str:
        if not self.largura or not self.altura:
            return "?"
        r = self.largura / self.altura
        for nome, alvo in (("9:16", 9 / 16), ("16:9", 16 / 9), ("1:1", 1.0), ("4:3", 4 / 3), ("3:4", 3 / 4)):
            if abs(r - alvo) < 0.02:
                return nome
        return f"{self.largura}x{self.altura}"

    @property
    def nativo_1080(self) -> bool:
        return min(self.largura, self.altura) >= 1080

    def as_dict(self) -> dict:
        d = asdict(self)
        d.update(proporcao=self.proporcao, nativo_1080=self.nativo_1080)
        return d


def _ffprobe() -> str:
    b = shutil.which("ffprobe")
    if not b:
        raise RuntimeError("ffprobe não encontrado no PATH")
    return b


def probe(path: Path, timeout: float = 60) -> MediaInfo:
    try:
        out = subprocess.run(  # noqa: S603 - lista de argumentos, binário resolvido no PATH
            [_ffprobe(), "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
             str(Path(path).resolve())],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return MediaInfo(str(path), False, "ffprobe excedeu o tempo")
    if out.returncode != 0:
        return MediaInfo(str(path), False, (out.stderr or "ffprobe falhou").strip()[:300])
    d = json.loads(out.stdout or "{}")
    streams = d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video" and not s.get("disposition", {}).get(
        "attached_pic")), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fps = 0.0
    if v and v.get("avg_frame_rate", "0/0") not in ("0/0", ""):
        fps = float(Fraction(v["avg_frame_rate"]))
    dur = float(d.get("format", {}).get("duration") or 0)
    vdur = float(v.get("duration") or dur) if v else 0.0
    info = MediaInfo(
        path=str(path), ok=bool(v) and dur > 0, duracao_s=dur, duracao_video_s=vdur,
        largura=int(v.get("width", 0)) if v else 0, altura=int(v.get("height", 0)) if v else 0, fps=fps,
        tem_video=bool(v), tem_audio=bool(a), codec_video=v.get("codec_name", "") if v else "",
    )
    if not info.ok:
        info.erro = "sem trilha de vídeo legível ou duração zero"
    return info


def long_is_exact(info: MediaInfo, alvo_s: float = 480.0) -> tuple[bool, str]:
    """08:00 com tolerância de um quadro na trilha de vídeo (Prompt GOD 03.C)."""
    if not info.fps:
        return False, "fps desconhecido"
    tol = 1.0 / info.fps
    diff = info.duracao_video_s - alvo_s
    ok = abs(diff) <= tol + 1e-6
    return ok, f"trilha de vídeo {info.duracao_video_s:.3f}s, alvo {alvo_s:.0f}s ± {tol:.4f}s (diferença {diff:+.3f}s)"
