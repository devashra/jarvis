"""`python -m jarvis.cli ops <comando em português>` — porta de entrada única dos comandos.

Exemplos:
  ops status | ops agentes | ops hunter | ops hunter gta | ops hunter detalhes | ops proximo hunter gta
  ops roteiro [--raiz <Videos Claude>] [--longo-gta] [--escolha canal=arquivo]
  ops validar <canal> <pasta> [--longo-gta]
  ops hardware | ops codex-status | ops consultar-openai "<tarefa>"
  ops propor-prompt <agente> <arquivo.md> <criador> "<problema>" "<hipotese>" "<alteracoes>" <evidencia...>
  ops avaliar-prompt <id> <avaliador> <tecnica|desempenho> <metrica> <antes> <depois> <fonte...>
  ops decidir-prompt <id> <aprovador> | ops reverter-prompt <agente> | ops evolucao [agente]
  ops pausar <tarefa|canal> | ops continuar <tarefa|canal> | ops recuperar | ops memoria | ops custos
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from jarvis.ops import channels as C
from jarvis.ops import commands as K
from jarvis.ops import hunter as H
from jarvis.ops import jarvis_home, videos_root
from jarvis.ops.state import TaskStore


def _opt(args: list[str], flag: str) -> str | None:
    if flag in args:
        i = args.index(flag)
        v = args[i + 1] if i + 1 < len(args) else None
        del args[i:i + 2]
        return v
    return None


def _flag(args: list[str], flag: str) -> bool:
    if flag in args:
        args.remove(flag)
        return True
    return False


def h_status(store: TaskStore, **_) -> dict:
    from jarvis.ops import codex
    from jarvis.ops.registry import ROLES

    chs = C.active()
    sel = {k: (H.pending(store, k) or {}).get("status", "nenhuma") for k, c in chs.items() if c.hunter_on}
    return {
        "tarefas_por_estado": store.summary(),
        "aguardando_bruto": [t.channel for t in store.list("WAITING_INPUT")],
        "aguardando_aprovacao": [t.id for t in store.list("WAITING_APPROVAL")],
        "canais_ativos": {k: {"fluxo": c.fluxo, "entregas_por_rodada": c.quota()} for k, c in chs.items()},
        "lote_completo_esperado": C.expected_batch_total(chs),
        "hunter": sel,
        "codex": codex.status().status,
        "youtube_data_api": "configurada" if __import__("os").environ.get("YOUTUBE_API_KEY") else "sem chave",
        "papeis": len(ROLES),
        "pasta_videos": str(videos_root() or "não configurada (JARVIS_VIDEOS_ROOT)"),
    }


def h_agentes(**_) -> dict:
    from jarvis.ops.registry import ROLES

    return {"total": len(ROLES), "papeis": [f"{r.n:02d} {r.nome} → {r.tipo}: {r.impl}" for r in ROLES]}


def h_hunter(store: TaskStore, res: K.Resolved, args: list[str], **_) -> str:
    from jarvis.ops import hunter_run

    rs = hunter_run.run(C.active(), store, only=res.canal)
    return H.format_details(rs) if res.detalhes else H.format_short(rs)


def h_proximo_hunter(store: TaskStore, res: K.Resolved, **_) -> str:
    alvo = [res.canal] if res.canal else [k for k, c in C.active().items() if c.hunter_on]
    rs: dict[str, dict | Exception | None] = {k: H.next_pick(store, k) for k in alvo}
    return H.format_short(rs)


def h_roteiro(store: TaskStore, res: K.Resolved, args: list[str], **_) -> dict:
    from jarvis.ops import roteiro

    raiz = _opt(args, "--raiz")
    root = Path(raiz) if raiz else videos_root()
    if not root:
        return {"erro": "defina JARVIS_VIDEOS_ROOT ou passe --raiz com a pasta 'Videos Claude'"}
    longo = _flag(args, "--longo-gta") or "longo" in res.resto
    esc: dict[str, str] = {}
    while (item := _opt(args, "--escolha")) is not None:
        nome, _sep, arq = item.partition("=")
        esc[nome] = arq
    chs = C.active()
    if res.canal:
        chs = {res.canal: chs[res.canal]}
    return roteiro.plan(chs, root, store, longo_gta=longo, escolhas=esc)


def h_validar(args: list[str], **_) -> dict:
    from jarvis.ops import roteiro

    longo = _flag(args, "--longo-gta")
    if len(args) < 2:
        return {"uso": "ops validar <canal> <pasta-de-entrega> [--longo-gta]"}
    canal, pasta = args[0], Path(args[1])
    return roteiro.validate_delivery(C.load_all(incluir_teste=True)[canal], pasta, longo_extra=longo)


def h_pausar(store: TaskStore, args: list[str], res: K.Resolved, **_) -> dict:
    return _bulk(store, args, res, {"PENDING", "RUNNING", "WAITING_INPUT"}, "PAUSED")


def h_continuar(store: TaskStore, args: list[str], res: K.Resolved, **_) -> dict:
    return _bulk(store, args, res, {"PAUSED"}, "PENDING")


def _bulk(store: TaskStore, args: list[str], res: K.Resolved, frm: set[str], to: str) -> dict:
    alvo = [a for a in args if a.startswith("t_")]
    tasks = [store.get(a) for a in alvo] if alvo else [
        t for t in store.list(channel=res.canal) if t.state in frm]
    done = []
    for t in tasks:
        if t.state in frm:
            store.transition(t.id, to, f"comando {to.lower()}")
            done.append(t.id)
    return {"alteradas": done, "novo_estado": to}


def h_recuperar(store: TaskStore, **_) -> dict:
    return {"recuperadas": store.recover()}


def h_memoria(**_) -> dict:
    base = jarvis_home() / "memory"
    return {"arquivos": sorted(str(p.relative_to(base)) for p in base.rglob("*.md"))} if base.exists() else {}


def h_evolucao(args: list[str], **_) -> list:
    from jarvis.ops import prompts

    return [{k: m.get(k) for k in ("id", "agente", "classe", "decisao", "motivo", "data")}
            for m in prompts.history(args[0] if args else None)]


def h_reverter(args: list[str], **_) -> dict:
    from jarvis.ops import prompts

    return {"restaurado": prompts.rollback(args[0])}


def h_custos(**_) -> dict:
    from jarvis.cost import CostLedger

    led = CostLedger()
    return {"gasto_mes_brl": led.spent_this_month(), "orcamento_brl": led.budget,
            "ordem_de_escolha": ["cache", "script", "ferramenta local", "modelo local", "modelo barato",
                                 "modelo avançado"]}


def h_consultar_openai(args: list[str], res: K.Resolved, raw: str = "", **_) -> dict:
    from jarvis.ops import codex

    partes = raw.split(maxsplit=2)
    tarefa = " ".join(a for a in args if not a.startswith("--")) or (partes[2] if len(partes) > 2 else "")
    if not tarefa:
        return {"uso": "ops consultar-openai \"<tarefa delimitada>\""}
    r = codex.ask(tarefa, Path.cwd())
    return r.__dict__


HANDLERS: dict[str, Callable[..., object]] = {
    "status": h_status, "agentes": h_agentes, "hunter": h_hunter, "proximo_hunter": h_proximo_hunter,
    "roteiro": h_roteiro, "validar": h_validar, "pausar": h_pausar, "continuar": h_continuar,
    "recuperar": h_recuperar, "memoria": h_memoria, "evolucao": h_evolucao, "reverter": h_reverter,
    "custos": h_custos, "consultar_openai": h_consultar_openai,
}


def main(argv: list[str]) -> object:
    if not argv or argv[0] in {"-h", "--help"}:
        return __doc__
    store = TaskStore()
    sub, rest = argv[0], list(argv[1:])
    if sub == "hardware":
        from jarvis.ops import hardware

        return hardware.probe()
    if sub == "codex-status":
        from jarvis.ops import codex

        return codex.status().__dict__
    if sub == "consultar-openai":
        return h_consultar_openai(rest, K.Resolved(None, None, ""))
    if sub == "validar":
        return h_validar(rest)
    if sub == "reverter-prompt":
        return h_reverter(rest)
    if sub == "propor-prompt":
        from jarvis.ops import prompts

        agent, f, creator, problem, hyp, changes, *ev = rest
        return prompts.propose(agent, Path(f).read_text(encoding="utf-8"), creator, problem, ev, hyp, changes)
    if sub == "avaliar-prompt":
        from jarvis.ops import prompts

        cid, avaliador, tipo, metric, before, after, *src = rest
        return prompts.evaluate(cid, avaliador, tipo, {metric: float(before)}, {metric: float(after)}, src, metric)
    if sub == "decidir-prompt":
        from jarvis.ops import prompts

        return prompts.decide(rest[0], rest[1])
    # linguagem natural / comandos da seção 17: separa opções (--x) do texto
    words = [a for a in argv if not a.startswith("--")]
    opts = [a for a in argv if a.startswith("--")]
    flags_with_value = {"--raiz", "--escolha"}
    extra: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] in flags_with_value and i + 1 < len(argv):
            extra += [argv[i], argv[i + 1]]
            if argv[i + 1] in words:
                words.remove(argv[i + 1])
            i += 2
            continue
        if argv[i] in opts or argv[i].startswith("t_"):
            extra.append(argv[i])
        i += 1
    res = K.resolve(" ".join(words))
    if not res.comando:
        return {"erro": "comando não reconhecido", "comandos": [c.nome for c in K.COMMANDS]}
    if not res.comando.handler:
        return {"comando": res.comando.nome, "rota": {"subagentes": list(res.comando.agentes),
                                                      "skills": list(res.comando.skills)},
                "canal": res.canal, "observacao": res.comando.descricao or "executado pela sessão JARVIS"}
    out = HANDLERS[res.comando.handler](store=store, res=res, args=extra, raw=" ".join(words))
    return out


def render(out: object) -> str:
    return out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, indent=2, default=str)
