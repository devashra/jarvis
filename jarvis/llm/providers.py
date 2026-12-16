"""Adaptadores de provedores. Cada um usa o SDK oficial do fornecedor (sem intermediários como LiteLLM,
que sofreu dois ataques de cadeia de suprimentos em 2026)."""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path
from typing import Any

from jarvis.config import ROOT, settings
from jarvis.llm.base import LLMResult, Message, ProviderSpec, ProviderUnavailable

CATALOG = ROOT / "config" / "providers.toml"


def load_specs(path: Path = CATALOG) -> dict[str, ProviderSpec]:
    data = tomllib.loads(path.read_text())
    specs = {}
    for name, d in data.get("providers", {}).items():
        specs[name] = ProviderSpec(
            name=name,
            kind=d["kind"],
            capabilities=d.get("capabilities", []),
            price_in=d.get("price_in"),
            price_out=d.get("price_out"),
            key_env=d.get("key_env"),
            default_model=d.get("default_model"),
            default_base_url=d.get("default_base_url"),
            base_url_env=d.get("base_url_env"),
            description=d.get("description", ""),
        )
    return specs


class OfflineProvider:
    """Motor determinístico — NÃO é IA. Garante que o sistema funcione (e seja testável) sem rede nem custos."""

    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    def complete(self, messages: list[Message], model: str | None = None, max_tokens: int = 1024) -> LLMResult:
        last = next((m.content for m in reversed(messages) if m.role == "user"), "")
        system = next((m.content for m in messages if m.role == "system"), "")
        role = re.search(r"Você é o agente ([\w-]+)", system)
        who = role.group(1) if role else "assistente"
        words = re.findall(r"\w+", last.lower())
        keywords = sorted(set(w for w in words if len(w) > 4), key=words.index)[:6]
        text = f"[offline:{who}] Tarefa recebida: {last[:200]}\nPalavras-chave: {', '.join(keywords)}"
        return LLMResult(text, self.spec.name, "offline-v1", len(last) // 4, len(text) // 4)


class OpenAICompatProvider:
    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    def _client(self):
        from openai import OpenAI

        base = os.getenv(self.spec.base_url_env or "", "") or self.spec.default_base_url
        key = os.getenv(self.spec.key_env, "") if self.spec.key_env else "ollama"
        if not key:
            raise ProviderUnavailable(f"{self.spec.name}: chave {self.spec.key_env} ausente")
        return OpenAI(base_url=base, api_key=key, timeout=60)

    def complete(self, messages: list[Message], model: str | None = None, max_tokens: int = 1024) -> LLMResult:
        r = self._client().chat.completions.create(
            model=model or self.spec.default_model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            max_tokens=max_tokens,
        )
        u = r.usage
        text = re.sub(r"<think>.*?</think>\s*", "", r.choices[0].message.content or "", flags=re.DOTALL)
        return LLMResult(
            text.strip(), self.spec.name, r.model, getattr(u, "prompt_tokens", 0), getattr(u, "completion_tokens", 0)
        )


class AnthropicProvider:
    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    def complete(self, messages: list[Message], model: str | None = None, max_tokens: int = 1024) -> LLMResult:
        import anthropic

        if not os.getenv("ANTHROPIC_API_KEY"):
            raise ProviderUnavailable("anthropic: chave ANTHROPIC_API_KEY ausente")
        system = "\n".join(m.content for m in messages if m.role == "system")
        kwargs: dict[str, Any] = {
            "model": model or self.spec.default_model or "claude-sonnet-5-5",
            "max_tokens": max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in messages if m.role != "system"],
        }
        if system:
            kwargs["system"] = system
        r = anthropic.Anthropic().messages.create(**kwargs)
        text = "".join(b.text for b in r.content if b.type == "text")
        return LLMResult(text, "anthropic", r.model, r.usage.input_tokens, r.usage.output_tokens)


class GeminiProvider:
    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    def complete(self, messages: list[Message], model: str | None = None, max_tokens: int = 1024) -> LLMResult:
        from google import genai
        from google.genai import types

        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ProviderUnavailable("gemini: chave GEMINI_API_KEY ausente")
        system = "\n".join(m.content for m in messages if m.role == "system") or None
        contents = [
            types.Content(role="model" if m.role == "assistant" else "user", parts=[types.Part(text=m.content)])
            for m in messages
            if m.role != "system"
        ]
        model_name = model or self.spec.default_model or "gemini-2.5-flash"
        r = genai.Client(api_key=key).models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=max_tokens),
        )
        u = r.usage_metadata
        return LLMResult(
            r.text or "",
            "gemini",
            model_name,
            getattr(u, "prompt_token_count", 0) or 0,
            getattr(u, "candidates_token_count", 0) or 0,
        )


KINDS = {
    "offline": OfflineProvider,
    "openai_compat": OpenAICompatProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
}


def build(spec: ProviderSpec):
    return KINDS[spec.kind](spec)


def is_configured(spec: ProviderSpec) -> bool:
    """Habilitado explicitamente pelo usuário E com credencial presente (offline sempre disponível)."""
    if spec.name == "offline":
        return True
    if spec.name not in settings.enabled:
        return False
    return spec.key_env is None or bool(os.getenv(spec.key_env))
