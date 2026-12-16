"""Controle de custos: livro-razão em SQLite + bloqueio rígido de chamadas pagas acima do orçamento.

Regra padrão: orçamento R$ 0 => somente provedores com preço 0 conhecido são permitidos.
Preço desconhecido (None) é tratado como pago.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from jarvis.config import settings
from jarvis.llm.base import LLMResult, ProviderSpec


class BudgetExceeded(RuntimeError):
    pass


class CostLedger:
    def __init__(self, db: Path | None = None, budget_brl: float | None = None, usd_to_brl: float | None = None):
        settings.ensure_dirs()
        self.db = db or settings.data_dir / "costs.db"
        self.budget = settings.monthly_budget_brl if budget_brl is None else budget_brl
        self.fx = usd_to_brl or settings.usd_to_brl
        with sqlite3.connect(self.db) as c:
            c.execute(
                "CREATE TABLE IF NOT EXISTS usage(ts REAL, month TEXT, provider TEXT, model TEXT,"
                " tin INT, tout INT, brl REAL)"
            )

    @staticmethod
    def _month() -> str:
        return time.strftime("%Y-%m")

    def spent_this_month(self) -> float:
        with sqlite3.connect(self.db) as c:
            return float(
                c.execute("SELECT COALESCE(SUM(brl),0) FROM usage WHERE month=?", (self._month(),)).fetchone()[0]
            )

    def estimate_brl(self, spec: ProviderSpec, tin: int, tout: int) -> float | None:
        if spec.price_in is None or spec.price_out is None:
            return None
        return (tin * spec.price_in + tout * spec.price_out) / 1e6 * self.fx

    def authorize(self, spec: ProviderSpec, est_in: int = 2000, est_out: int = 1000) -> None:
        est = self.estimate_brl(spec, est_in, est_out)
        if est is None:
            if self.budget <= 0:
                raise BudgetExceeded(f"{spec.name}: preço desconhecido e orçamento R$ 0 — bloqueado")
            return
        if est > 0 and self.spent_this_month() + est > self.budget:
            raise BudgetExceeded(
                f"{spec.name}: custo estimado R$ {est:.4f} ultrapassa o orçamento de R$ {self.budget:.2f}"
            )

    def record(self, spec: ProviderSpec, r: LLMResult) -> float:
        brl = self.estimate_brl(spec, r.input_tokens, r.output_tokens) or 0.0
        with sqlite3.connect(self.db) as c:
            c.execute(
                "INSERT INTO usage VALUES(?,?,?,?,?,?,?)",
                (time.time(), self._month(), r.provider, r.model, r.input_tokens, r.output_tokens, brl),
            )
        return brl
