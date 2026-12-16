"""Roteador multimodelo: escolhe o provedor conforme a tarefa, disponibilidade e orçamento,
com fallback automático. Nenhum fornecedor é obrigatório."""

from __future__ import annotations

from dataclasses import dataclass, field

import structlog

from jarvis.cost import BudgetExceeded, CostLedger
from jarvis.llm import providers as P
from jarvis.llm.base import LLMResult, Message, ProviderSpec, ProviderUnavailable

log = structlog.get_logger()

# Preferência por tipo de tarefa (ordem = prioridade). "offline" é sempre o último recurso.
TASK_PREFERENCES: dict[str, list[str]] = {
    "code": ["anthropic", "openai", "deepseek", "ollama", "openrouter"],
    "reasoning": ["anthropic", "openai", "gemini", "deepseek", "ollama"],
    "long_context": ["gemini", "anthropic", "openai"],
    "fast": ["groq", "gemini", "ollama", "openai"],
    "private": ["ollama"],
    "cheap": ["ollama", "gemini", "groq", "deepseek", "openrouter"],
    "chat": ["ollama", "gemini", "groq", "anthropic", "openai", "deepseek", "openrouter", "huggingface"],
}


@dataclass
class RouteDecision:
    task: str
    candidates: list[str]
    skipped: dict[str, str] = field(default_factory=dict)


class ModelRouter:
    def __init__(self, ledger: CostLedger | None = None, specs: dict[str, ProviderSpec] | None = None):
        self.specs = specs or P.load_specs()
        self.ledger = ledger or CostLedger()

    def plan(self, task: str = "chat") -> RouteDecision:
        order = TASK_PREFERENCES.get(task, TASK_PREFERENCES["chat"]) + ["offline"]
        decision = RouteDecision(task, [])
        for name in dict.fromkeys(order):
            spec = self.specs.get(name)
            if spec is None:
                continue
            if not P.is_configured(spec):
                decision.skipped[name] = "não habilitado ou sem credencial"
                continue
            try:
                self.ledger.authorize(spec)
            except BudgetExceeded as e:
                decision.skipped[name] = str(e)
                continue
            decision.candidates.append(name)
        return decision

    def complete(self, messages: list[Message], task: str = "chat", max_tokens: int = 1024) -> LLMResult:
        decision = self.plan(task)
        errors: dict[str, str] = {}
        for name in decision.candidates:
            spec = self.specs[name]
            try:
                result = P.build(spec).complete(messages, max_tokens=max_tokens)
                cost = self.ledger.record(spec, result)
                result.meta.update({"task": task, "cost_brl": cost, "skipped": decision.skipped, "errors": errors})
                log.info("llm.call", provider=name, model=result.model, task=task, cost_brl=cost)
                return result
            except (ProviderUnavailable, Exception) as e:  # noqa: BLE001 - fallback para o próximo provedor
                errors[name] = f"{type(e).__name__}: {e}"[:300]
                log.warning("llm.fallback", provider=name, error=errors[name])
        raise RuntimeError(f"Nenhum provedor disponível para '{task}': {errors or decision.skipped}")
