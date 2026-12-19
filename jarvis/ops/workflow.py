"""Graph Engineering: grafo de execução simples e determinístico (Prompt GOD seção 04).

Dependências explícitas, níveis paralelizáveis, ramos condicionais, aprovação humana,
cancelamento e retomada (o estado de cada nó fica no TaskStore). LangGraph continua
disponível em jarvis/agents/graph.py para conversas abertas; aqui não traria ganho mensurável.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from jarvis.ops.state import TaskStore


@dataclass
class Node:
    id: str
    agente: str
    deps: list[str] = field(default_factory=list)
    condicao: Callable[[dict], bool] | None = None
    aprovacao_humana: bool = False
    alternativa: str | None = None      # nó de rota alternativa se este falhar


class CycleError(ValueError):
    pass


class Workflow:
    def __init__(self, nome: str, nodes: list[Node]):
        self.nome = nome
        self.nodes = {n.id: n for n in nodes}
        for n in nodes:
            for d in n.deps:
                if d not in self.nodes:
                    raise ValueError(f"{n.id} depende de {d}, que não existe")
        self.levels()

    def levels(self) -> list[list[str]]:
        """Ordem topológica em níveis: nós do mesmo nível podem rodar em paralelo."""
        indeg = {k: len(n.deps) for k, n in self.nodes.items()}
        out, ready = [], sorted(k for k, v in indeg.items() if v == 0)
        seen = 0
        while ready:
            out.append(ready)
            seen += len(ready)
            nxt = []
            for k, n in self.nodes.items():
                if any(d in ready for d in n.deps):
                    indeg[k] -= sum(1 for d in n.deps if d in ready)
                    if indeg[k] == 0:
                        nxt.append(k)
            ready = sorted(nxt)
        if seen != len(self.nodes):
            raise CycleError(f"{self.nome}: ciclo nas dependências")
        return out

    def run(self, store: TaskStore, run_id: str, execute: Callable[[Node, dict], dict],
            ctx: dict | None = None, approved: set[str] | None = None, cancel: Callable[[], bool] = lambda: False,
            channel: str = "*") -> dict:
        """Executa (ou retoma) o grafo. Nós concluídos em execuções anteriores são pulados."""
        ctx = dict(ctx or {})
        approved = approved or set()
        status: dict[str, str] = {}
        for level in self.levels():
            for nid in level:
                n = self.nodes[nid]
                key = f"wf:{self.nome}:{run_id}:{nid}"
                t, _ = store.create(channel, f"{self.nome}/{nid}", n.agente, key, deps=n.deps)
                if t.state == "COMPLETED":
                    status[nid] = "COMPLETED"
                    ctx.update(t.result)
                    continue
                if cancel():
                    if t.state not in ("CANCELLED",):
                        store.transition(t.id, "CANCELLED", "cancelado pelo usuário")
                    status[nid] = "CANCELLED"
                    continue
                if any(status.get(d) not in ("COMPLETED", "SKIPPED") for d in n.deps):
                    status[nid] = "BLOCKED"
                    continue
                if n.condicao and not n.condicao(ctx):
                    status[nid] = "SKIPPED"
                    continue
                if n.aprovacao_humana and nid not in approved:
                    if t.state != "WAITING_APPROVAL":
                        store.transition(t.id, "WAITING_APPROVAL", "aguardando aprovação do Daniel")
                    status[nid] = "WAITING_APPROVAL"
                    continue
                if t.state in ("WAITING_APPROVAL", "FAILED", "PAUSED", "RUNNING"):
                    t = store.transition(t.id, "PENDING", "retomada")
                store.transition(t.id, "RUNNING", "retomada da validação" if t.state == "VALIDATING" else "")
                try:
                    res = execute(n, ctx) or {}
                    store.transition(t.id, "VALIDATING")
                    store.transition(t.id, "COMPLETED", result=res, progress=1.0)
                    ctx.update(res)
                    status[nid] = "COMPLETED"
                except Exception as e:
                    store.transition(t.id, "FAILED", str(e)[:300])
                    status[nid] = "FAILED"
                    if n.alternativa and n.alternativa in self.nodes:
                        ctx["_falhou"] = nid
        return {"workflow": self.nome, "run": run_id, "status": status, "ctx": ctx}


def roteiro_workflow(channel: str, fluxo: str) -> Workflow:
    """Fluxo vertical de referência (Hunter → título → entrega manual → Roteiro → validação)."""
    if fluxo == "bruto":
        nodes = [
            Node("recebimento", "content-acquisition"),
            Node("destaques", "highlight-detector", ["recebimento"]),
            Node("dna", "dna-concorrente"),
            Node("seo", "seo-palavras-chave"),
            Node("titulos", "titulos", ["dna", "seo"]),
            Node("ganchos", "construtor-de-ganchos", ["destaques", "titulos"]),
            Node("roteiro", "ghostwriter", ["ganchos"]),
            Node("identidade", "identidade-do-canal"),
            Node("edicao", "video-editor", ["roteiro", "identidade", "destaques"]),
            Node("thumbnail", "thumbnails", ["titulos", "identidade"]),
            Node("qa", "quality-auditor", ["edicao", "thumbnail"]),
            Node("compliance", "compliance-auditor", ["qa"]),
            Node("entrega", "publishing-manager", ["compliance"]),
        ]
    else:
        nodes = [
            Node("dna", "dna-concorrente"),
            Node("seo", "seo-palavras-chave"),
            Node("titulos", "titulos", ["dna", "seo"]),
            Node("ganchos", "construtor-de-ganchos", ["titulos"]),
            Node("roteiro", "ghostwriter", ["ganchos"]),
            Node("identidade", "identidade-do-canal"),
            Node("render", "video-producer", ["roteiro", "identidade"]),
            Node("thumbnail", "thumbnails", ["titulos", "identidade"]),
            Node("qa", "quality-auditor", ["render", "thumbnail"]),
            Node("compliance", "compliance-auditor", ["qa"]),
            Node("entrega", "publishing-manager", ["compliance"]),
        ]
    return Workflow(f"roteiro-{channel}", nodes)
