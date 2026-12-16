"""Agentes, delegação, memória persistente e controle de custos (offline, sem custos)."""

import pytest

from jarvis.agents.graph import build_graph, sqlite_checkpointer
from jarvis.cost import BudgetExceeded, CostLedger
from jarvis.llm.base import ProviderSpec
from jarvis.llm.router import ModelRouter
from jarvis.memory.store import HashingEmbedder, MemoryStore


@pytest.fixture
def stack(tmp):
    mem = MemoryStore(tmp / "m.db", embedder=HashingEmbedder())
    router = ModelRouter(ledger=CostLedger(tmp / "c.db", budget_brl=0))
    return mem, router


def test_router_never_uses_unauthorized_or_paid_providers(stack, monkeypatch):
    _, router = stack
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")  # chave presente, mas provedor NÃO habilitado
    d = router.plan("code")
    assert d.candidates == ["offline"]
    assert "openai" in d.skipped


def test_budget_blocks_unknown_price_when_zero(tmp):
    ledger = CostLedger(tmp / "c.db", budget_brl=0)
    paid = ProviderSpec("x", "openai_compat", ["chat"], None, None)
    with pytest.raises(BudgetExceeded):
        ledger.authorize(paid)
    ledger.authorize(ProviderSpec("free", "offline", ["chat"], 0.0, 0.0))


def test_budget_blocks_when_estimate_exceeds(tmp):
    ledger = CostLedger(tmp / "c.db", budget_brl=0.01, usd_to_brl=5.5)
    pricey = ProviderSpec("p", "openai_compat", ["chat"], 10.0, 30.0)
    with pytest.raises(BudgetExceeded):
        ledger.authorize(pricey, 2000, 1000)


def test_delegation_and_parallel_agents(stack, tmp):
    mem, router = stack
    g = build_graph(router, mem, sqlite_checkpointer(tmp / "ck.db"))
    out = g.invoke({"request": "Pesquise dados e escreva um roteiro de vídeo"}, {"configurable": {"thread_id": "a"}})
    agents = {r["agent"] for r in out["results"]}
    assert {"researcher", "scriptwriter", "video_producer"} <= agents
    assert "analyst" not in agents
    assert out["review"].startswith("3/3")


def test_state_and_memory_persist_across_restarts(tmp):
    mem = MemoryStore(tmp / "m.db", embedder=HashingEmbedder())
    router = ModelRouter(ledger=CostLedger(tmp / "c.db", budget_brl=0))
    g = build_graph(router, mem, sqlite_checkpointer(tmp / "ck.db"))
    g.invoke({"request": "analise a receita do mês"}, {"configurable": {"thread_id": "p"}})
    mem.conn.close()
    # "Reinicia" o sistema: novas instâncias leem o mesmo disco.
    mem2 = MemoryStore(tmp / "m.db", embedder=HashingEmbedder())
    assert mem2.count() == 1
    assert "receita" in mem2.search("receita do mês", k=1)[0]["text"]
    g2 = build_graph(router, mem2, sqlite_checkpointer(tmp / "ck.db"))
    assert g2.get_state({"configurable": {"thread_id": "p"}}).values["review"].startswith("1/1")
