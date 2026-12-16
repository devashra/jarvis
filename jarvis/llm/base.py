from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Message:
    role: str  # system | user | assistant
    content: str


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    meta: dict = field(default_factory=dict)


@dataclass
class ProviderSpec:
    name: str
    kind: str
    capabilities: list[str]
    price_in: float | None
    price_out: float | None
    key_env: str | None = None
    default_model: str | None = None
    default_base_url: str | None = None
    base_url_env: str | None = None
    description: str = ""

    @property
    def is_free(self) -> bool:
        return self.price_in == 0 and self.price_out == 0


class Provider(Protocol):
    spec: ProviderSpec

    def complete(self, messages: list[Message], model: str | None = None, max_tokens: int = 1024) -> LLMResult: ...


class ProviderUnavailable(RuntimeError):
    pass
