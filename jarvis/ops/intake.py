"""Content Acquisition — recebimento MANUAL de brutos (Prompt GOD 03.C, papel 41).

O Daniel baixa e coloca o bruto na pasta Brutos do canal. Este módulo só LÊ:
ignora parciais, espera o tamanho estabilizar, valida com ffprobe, deduplica por impressão
digital e aplica a ordem configurada. Nunca baixa nada e nunca altera o bruto original.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from jarvis.ops.channels import Channel
from jarvis.ops.media_check import MediaInfo, fingerprint, probe
from jarvis.ops.state import TaskStore

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
PARTIAL_EXT = {".part", ".crdownload", ".tmp", ".download", ".partial", ".ytdl", ".aria2", ".opdownload"}
STABLE_AFTER_S = 10.0


@dataclass
class Intake:
    channel: str
    status: str                     # READY | WAITING_INPUT | AMBIGUOUS | WAITING_STABLE | INVALID
    escolhido: dict | None = None
    candidatos: list[dict] = field(default_factory=list)
    ignorados: list[dict] = field(default_factory=list)
    mensagem: str = ""


def _is_partial(p: Path) -> bool:
    n = p.name.lower()
    return (p.suffix.lower() in PARTIAL_EXT or n.startswith(("~", ".")) or n.endswith((".part.mp4",))
            or any(n.endswith(e + ".mp4") for e in PARTIAL_EXT))


def _stable(store: TaskStore, p: Path, now: float, wait_s: float) -> bool:
    """Estável = mesmo tamanho e mtime em duas observações separadas por wait_s (persistidas)."""
    st = p.stat()
    cur = {"size": st.st_size, "mtime": st.st_mtime, "seen": now}
    prev = store.kv_get("intake_obs", str(p))
    if prev and prev["size"] == cur["size"] and prev["mtime"] == cur["mtime"]:
        return now - prev["seen"] >= wait_s
    store.kv_set("intake_obs", str(p), cur)
    return False


def scan(ch: Channel, root: Path, store: TaskStore, wait_s: float = STABLE_AFTER_S,
         now: float | None = None, escolha: str | None = None) -> Intake:
    """Examina a pasta Brutos. 'escolha' = nome do arquivo indicado pelo Daniel em caso de ambiguidade."""
    now = time.time() if now is None else now
    d = ch.brutos_dir(root)
    res = Intake(ch.id, "WAITING_INPUT")
    if not d.is_dir():
        res.mensagem = f"pasta não encontrada: {d}"
        return res
    novos: list[tuple[Path, MediaInfo, str]] = []
    pendentes_estab = 0
    for p in sorted(d.iterdir()):
        if not p.is_file():
            continue
        if _is_partial(p):
            res.ignorados.append({"arquivo": p.name, "motivo": "arquivo parcial"})
            continue
        if p.suffix.lower() not in VIDEO_EXT:
            res.ignorados.append({"arquivo": p.name, "motivo": "não é vídeo"})
            continue
        if wait_s > 0 and not _stable(store, p, now, wait_s):
            pendentes_estab += 1
            res.ignorados.append({"arquivo": p.name, "motivo": "aguardando tamanho estabilizar"})
            continue
        fp = fingerprint(p)
        if store.is_processed(fp):
            res.ignorados.append({"arquivo": p.name, "motivo": "já processado (mesma impressão digital)"})
            continue
        if any(fp == x[2] for x in novos):
            res.ignorados.append({"arquivo": p.name, "motivo": "duplicata de outro arquivo novo"})
            continue
        info = probe(p)
        if not info.ok:
            res.ignorados.append({"arquivo": p.name, "motivo": f"inválido: {info.erro}"})
            continue
        if not info.tem_audio:
            res.ignorados.append({"arquivo": p.name, "motivo": "sem faixa de áudio"})
            continue
        novos.append((p, info, fp))
    res.candidatos = [{"arquivo": p.name, "fingerprint": fp, **i.as_dict()} for p, i, fp in novos]
    if not novos:
        res.status = "WAITING_STABLE" if pendentes_estab else "WAITING_INPUT"
        res.mensagem = "aguardando cópia terminar" if pendentes_estab else "pasta Brutos vazia ou sem bruto novo válido"
        return res
    if escolha:
        sel = [x for x in novos if x[0].name == escolha]
        if not sel:
            res.status, res.mensagem = "AMBIGUOUS", f"arquivo indicado não encontrado entre os válidos: {escolha}"
            return res
    elif len(novos) == 1 or not ch.fonte_unica:
        sel = novos
    elif ch.ordem_brutos == "mais_antigo":
        sel = [min(novos, key=lambda x: (x[0].stat().st_mtime, x[0].name))]
    elif ch.ordem_brutos == "mais_novo":
        sel = [max(novos, key=lambda x: (x[0].stat().st_mtime, x[0].name))]
    else:
        res.status = "AMBIGUOUS"
        res.mensagem = "vários brutos novos; indique qual arquivo usar: " + ", ".join(x[0].name for x in novos)
        return res
    p, info, fp = sel[0]
    res.status = "READY"
    res.escolhido = {"arquivo": p.name, "caminho": str(p), "fingerprint": fp, **info.as_dict()}
    avisos = []
    if not info.nativo_1080:
        avisos.append(f"resolução nativa {info.largura}x{info.altura}: não anunciar como 1080p")
    if ch.entregas.longo and info.duracao_s < ch.entregas.longo_s:
        avisos.append(f"bruto de {info.duracao_s:.0f}s não comporta o longo de {ch.entregas.longo_s:.0f}s")
    res.mensagem = "; ".join(avisos)
    return res
