"""Painel de controle local da Viana Enterprise (Prompt GOD seção 16).

Só dados reais do estado (_JARVIS/state, logs, prompts, canais). Sem métricas inventadas:
o que ainda não tem fonte aparece como "sem dados". Servir só em 127.0.0.1.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from jarvis.ops import channels as C
from jarvis.ops import jarvis_home
from jarvis.ops.registry import ROLES
from jarvis.ops.state import TaskStore, TransitionError
from jarvis.ops.workflow import roteiro_workflow

router = APIRouter(prefix="/ops", tags=["viana"])
ACTIONS = {"pausar": "PAUSED", "continuar": "PENDING", "cancelar": "CANCELLED"}


def _store() -> TaskStore:
    return TaskStore()


@router.get("/status")
def status() -> dict:
    from jarvis.ops import codex

    s = _store()
    chs = C.active()
    return {
        "tarefas": s.summary(),
        "canais": {k: {"nome": c.nome, "fluxo": c.fluxo, "por_rodada": c.quota()} for k, c in chs.items()},
        "lote_esperado": C.expected_batch_total(chs),
        "integracoes": {"codex": codex.status().status},
        "metricas_de_audiencia": "sem dados (contas ainda não conectadas)",
    }


@router.get("/tasks")
def tasks(state: str | None = None, channel: str | None = None) -> list[dict]:
    return [t.as_dict() for t in _store().list(state, channel)]


@router.post("/tasks/{tid}/{acao}")
def act(tid: str, acao: str) -> dict:
    if acao not in ACTIONS:
        raise HTTPException(400, f"ação deve ser uma de {sorted(ACTIONS)}")
    try:
        return _store().transition(tid, ACTIONS[acao], f"painel: {acao}").as_dict()
    except KeyError as e:
        raise HTTPException(404, "tarefa não encontrada") from e
    except TransitionError as e:
        raise HTTPException(409, str(e)) from e


@router.get("/agents")
def agents() -> list[dict]:
    return [r.__dict__ for r in ROLES]


@router.get("/graph/{channel}")
def graph(channel: str) -> dict:
    ch = C.load_all().get(channel)
    if not ch:
        raise HTTPException(404, "canal desconhecido")
    wf = roteiro_workflow(channel, ch.fluxo)
    return {"niveis": wf.levels(), "nos": {k: {"agente": n.agente, "deps": n.deps} for k, n in wf.nodes.items()}}


@router.get("/prompts")
def prompt_history() -> list[dict]:
    from jarvis.ops import prompts

    return prompts.history()


@router.get("/logs")
def logs(limit: int = 200) -> list[dict]:
    files = sorted((jarvis_home() / "logs").glob("*.jsonl"))[-3:]
    lines: list[str] = []
    for f in files:
        lines += f.read_text(encoding="utf-8").splitlines()
    return [json.loads(x) for x in lines[-limit:]]


@router.get("/painel", response_class=HTMLResponse)
def painel() -> str:
    return (Path(__file__).parent / "painel.html").read_text(encoding="utf-8")
