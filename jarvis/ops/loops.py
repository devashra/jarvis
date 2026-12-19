"""Loop Engineering (Prompt GOD seções 04 e 08).

Ciclo: OBSERVAR → PLANEJAR → EXECUTAR → MEDIR → AVALIAR → CORRIGIR → VALIDAR → REGISTRAR → DECIDIR.
Cada ciclo tem objetivo, métrica, limites de custo/tempo/tentativas e critério de parada.
Interrompe sem progresso e recusa repetir a mesma hipótese.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

from jarvis.ops.state import MAX_ATTEMPTS, TaskStore


@dataclass
class LoopSpec:
    nome: str
    objetivo: str
    metrica: str
    aprovacao: Callable[[float], bool]
    limite_tentativas: int = MAX_ATTEMPTS
    limite_tempo_s: float = 3600
    limite_custo_brl: float = 0.0
    melhora_minima: float = 1e-9
    passos: list[str] = field(default_factory=list)


@dataclass
class Attempt:
    hipotese: str
    valor: float
    custo_brl: float = 0.0
    nota: str = ""


@dataclass
class LoopResult:
    status: str                  # APROVADO | SEM_PROGRESSO | LIMITE_TENTATIVAS | LIMITE_TEMPO | LIMITE_CUSTO | ...
    tentativas: list[Attempt]
    melhor: float | None
    motivo: str


def run(spec: LoopSpec, step: Callable[[int, list[Attempt]], Attempt], store: TaskStore | None = None,
        clock: Callable[[], float] = time.monotonic) -> LoopResult:
    """step(i, historico) executa uma tentativa com uma hipótese NOVA e devolve a medição."""
    t0, gasto = clock(), 0.0
    hist: list[Attempt] = []
    best: float | None = None
    status, motivo = "LIMITE_TENTATIVAS", f"{spec.limite_tentativas} tentativas sem aprovação"
    for i in range(spec.limite_tentativas):
        if clock() - t0 > spec.limite_tempo_s:
            status, motivo = "LIMITE_TEMPO", f"passou de {spec.limite_tempo_s:.0f}s"
            break
        a = step(i, hist)
        if a.hipotese.strip().lower() in {h.hipotese.strip().lower() for h in hist}:
            status, motivo = "HIPOTESE_REPETIDA", "mesma hipótese sem mudar a estratégia"
            break
        hist.append(a)
        gasto += a.custo_brl
        if gasto > spec.limite_custo_brl + 1e-9:
            status, motivo = "LIMITE_CUSTO", f"custo R$ {gasto:.2f} > limite R$ {spec.limite_custo_brl:.2f}"
            break
        if spec.aprovacao(a.valor):
            best = a.valor if best is None else max(best, a.valor)
            status, motivo = "APROVADO", f"{spec.metrica} = {a.valor}"
            break
        if best is not None and a.valor - best < spec.melhora_minima:
            best = max(best, a.valor)
            status, motivo = "SEM_PROGRESSO", f"{spec.metrica} não melhorou ({a.valor} vs {best})"
            break
        best = a.valor if best is None else max(best, a.valor)
    res = LoopResult(status, hist, best, motivo)
    if store:
        store.log("loop.end", loop=spec.nome, status=status, motivo=motivo, tentativas=len(hist), custo=gasto)
    return res


# Os 8 ciclos independentes da seção 08 (definição declarativa; executados por quem tem o dado).
CYCLES = {
    "producao": ["demanda", "planejamento", "producao", "auditoria", "correcao", "entrega"],
    "qualidade": ["arquivo", "testes", "deteccao", "correcao_localizada", "validacao"],
    "desempenho": ["publicacao", "coleta_metricas", "analise", "hipoteses", "experimentos", "aprendizado"],
    "prompts": ["relatorio", "oportunidade", "novo_prompt", "testes", "comparacao", "aprovacao"],
    "tecnologia": ["pesquisa", "selecao", "seguranca", "benchmark", "comparacao", "recomendacao"],
    "economia": ["medicao_custo", "desperdicios", "otimizacao", "validacao_qualidade"],
    "manutencao": ["erro", "diagnostico", "correcao", "teste_regressao", "registro"],
    "metaotimizacao": ["avaliacao_loops", "ineficiencias", "proposta", "teste_isolado", "validacao_independente"],
}
LIMITS = {"profundidade_max": 3, "ciclos_max_por_tarefa": 3, "tempo_max_s": 4 * 3600, "custo_max_brl": 0.0}
