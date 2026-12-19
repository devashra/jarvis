"""Camada operacional da Viana Enterprise (Prompt GOD v2.0).

Módulos determinísticos que o JARVIS usa antes de gastar tokens:
canais, estado de tarefas, Hunter, recebimento de brutos, contrato do Roteiro,
validação de entregas, biblioteca de prompts, loops, grafo, hardware, Codex e comandos.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def jarvis_home() -> Path:
    """Raiz dos dados operacionais (_JARVIS). Configurável por JARVIS_HOME."""
    return Path(os.environ.get("JARVIS_HOME", ROOT / "_JARVIS"))


def videos_root() -> Path | None:
    """Pasta 'Videos Claude' do PC (ou uma cópia de teste). Sem variável = não configurada."""
    v = os.environ.get("JARVIS_VIDEOS_ROOT")
    return Path(v) if v else None
