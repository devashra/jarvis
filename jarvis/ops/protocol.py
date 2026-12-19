"""Protocolo de mensagens entre agentes (Prompt GOD, seção 14).

Só o necessário: conclusão, evidências e próxima ação. Raciocínio longo fica em arquivo.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from jarvis.ops.state import STATES

MAX_SUMMARY = 600


class AgentMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    channel: str = ""
    agent: str = Field(min_length=1)
    status: str
    summary: str = Field(max_length=MAX_SUMMARY)
    artifacts: list[str] = []
    evidence: list[str] = []
    metrics: dict = {}
    issues: list[str] = []
    next_action: str = ""
    requires_approval: bool = False

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        if v not in STATES:
            raise ValueError(f"status deve ser um de {STATES}")
        return v


def parse(raw: str | dict) -> AgentMessage:
    """Valida a saída de um agente. Texto fora do JSON é rejeitado (saída estruturada)."""
    if isinstance(raw, str):
        return AgentMessage.model_validate_json(raw)
    return AgentMessage.model_validate(raw)
