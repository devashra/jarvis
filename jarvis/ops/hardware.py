"""Inventário de hardware e ferramentas (antes de baixar modelos ou renderizar) + Resource Allocator."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess  # noqa: S404 - lista de argumentos, sem shell
from pathlib import Path

from jarvis.ops.state import TaskStore

TOOLS = ["ffmpeg", "ffprobe", "node", "npx", "uv", "git", "blender", "codex", "ollama", "nvidia-smi", "yt-dlp"]
MAX_DOWNLOAD_GB_SEM_AUTORIZACAO = 5
SLOTS = {"render": 1, "modelo_local": 1, "transcricao": 1}   # renderização com concorrência 1 (CLAUDE.md)


def _run(args: list[str], timeout: float = 10) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)  # noqa: S603
        return (r.stdout or r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _ram_gb() -> float | None:
    try:
        if hasattr(os, "sysconf") and "SC_PHYS_PAGES" in os.sysconf_names:
            return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1)
    except (ValueError, OSError):
        pass
    if platform.system() == "Windows":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        return round(int(out) / 1e9, 1) if out.isdigit() else None
    return None


def probe(path: Path | None = None) -> dict:
    gpus = []
    smi = shutil.which("nvidia-smi")
    if smi:
        out = _run([smi, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
        for line in out.splitlines():
            parts = [x.strip() for x in line.split(",")]
            if len(parts) == 3:
                gpus.append({"nome": parts[0], "vram_gb": round(float(parts[1]) / 1024, 1), "driver": parts[2]})
    du = shutil.disk_usage(path or Path.cwd())
    tools: dict[str, str | None] = {}
    for t in TOOLS:
        b = shutil.which(t)
        if not b:
            tools[t] = None
            continue
        flag = "-version" if t in ("ffmpeg", "ffprobe") else "--version"
        tools[t] = (_run([b, flag]).splitlines() or ["?"])[0][:80] if t != "nvidia-smi" else "ok"
    return {
        "so": f"{platform.system()} {platform.release()}",
        "cpu": platform.processor() or platform.machine(),
        "nucleos": os.cpu_count(),
        "ram_gb": _ram_gb(),
        "gpus": gpus,
        "cuda": bool(gpus),
        "disco_livre_gb": round(du.free / 1e9, 1),
        "ferramentas": tools,
    }


def can_download(size_gb: float, autorizado: bool = False) -> tuple[bool, str]:
    if size_gb > MAX_DOWNLOAD_GB_SEM_AUTORIZACAO and not autorizado:
        return False, f"download de {size_gb:.1f} GB precisa de autorização do Daniel (limite 5 GB)"
    return True, "ok"


def acquire_slot(store: TaskStore, kind: str, owner: str, ttl_s: float = 4 * 3600) -> bool:
    """Reserva uma vaga de recurso pesado. Sem vaga = reagendar, não disparar outra renderização."""
    for i in range(SLOTS.get(kind, 1)):
        if store.acquire(f"slot:{kind}:{i}", owner, ttl_s):
            return True
    return False


def release_slot(store: TaskStore, kind: str, owner: str) -> None:
    for i in range(SLOTS.get(kind, 1)):
        store.release(f"slot:{kind}:{i}", owner)
