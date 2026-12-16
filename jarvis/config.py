"""Configuração central do JARVIS.

Tudo que envolve custo ou autenticação começa DESATIVADO. Um provedor só é usado
quando (1) está habilitado em JARVIS_ENABLED_PROVIDERS e (2) sua chave existe no ambiente.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JARVIS_", env_file=".env", extra="ignore")

    data_dir: Path = ROOT / "data"
    models_dir: Path = ROOT / "models"
    output_dir: Path = ROOT / "output"

    # Provedores externos habilitados (lista separada por vírgula). Vazio = só local/offline.
    enabled_providers: str = ""
    # Orçamento mensal em BRL. 0 = nenhuma chamada paga é permitida.
    monthly_budget_brl: float = Field(default=0.0, ge=0)
    usd_to_brl: float = 5.5

    whisper_model: str = "faster-whisper-small"
    tts_voice: str = "pm_alex"
    ollama_base_url: str = "http://localhost:11434/v1"

    @property
    def enabled(self) -> set[str]:
        return {p.strip().lower() for p in self.enabled_providers.split(",") if p.strip()}

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.output_dir):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
