from pathlib import Path

import pytest

from jarvis.ops import commands as K
from jarvis.ops import loops, prompts
from jarvis.ops.registry import ROLES, ROTEIRO_ROLES, subagents
from jarvis.ops.workflow import CycleError, Node, Workflow, roteiro_workflow

AGENTS = Path(__file__).resolve().parents[2] / ".claude" / "agents"


@pytest.fixture
def adir(tmp_path):
    d = tmp_path / "agents"
    d.mkdir()
    (d / "titulos.md").write_text("---\nname: titulos\ntools: Read\nmodel: haiku\n---\nfaça títulos\n"
                                  "<!-- protegido -->\nnão publica\n<!-- /protegido -->\n", encoding="utf-8")
    return d


def _cand(adir, text="---\nname: titulos\ntools: Read\nmodel: haiku\n---\nfaça títulos de 40–60 caracteres\n"
          "<!-- protegido -->\nnão publica\n<!-- /protegido -->\n"):
    return prompts.propose("titulos", text, "engenheiro-de-melhorias", "títulos longos", ["qa:3 títulos > 60"],
                           "limite explícito reduz tamanho", "acrescenta limite", adir=adir)


def test_cannot_touch_protected_or_tools(home, adir):
    with pytest.raises(prompts.PromptGuardError):
        _cand(adir, (adir / "titulos.md").read_text().replace("tools: Read", "tools: Read, Bash"))
    with pytest.raises(prompts.PromptGuardError):
        _cand(adir, (adir / "titulos.md").read_text().replace("não publica", "pode publicar"))


def test_creator_cannot_evaluate_or_approve(home, adir):
    m = _cand(adir)
    with pytest.raises(prompts.PromptGuardError):
        prompts.evaluate(m["id"], "engenheiro-de-melhorias", "tecnica", {"ok": 0.5}, {"ok": 0.9}, ["a", "b", "c"], "ok")
    prompts.evaluate(m["id"], "avaliador-independente", "tecnica", {"ok": 0.5}, {"ok": 0.9}, ["a", "b", "c"], "ok")
    with pytest.raises(prompts.PromptGuardError):
        prompts.decide(m["id"], "engenheiro-de-melhorias", adir=adir)


def test_single_source_keeps_stable(home, adir):
    m = _cand(adir)
    # três cortes do mesmo bruto = uma fonte
    prompts.evaluate(m["id"], "avaliador-independente", "desempenho", {"ret": 0.3}, {"ret": 0.6},
                     ["bruto1", "bruto1", "bruto1"], "ret")
    d = prompts.decide(m["id"], "jarvis", adir=adir)
    assert d["decisao"] == "MANTIDA_ESTAVEL" and "faça títulos\n" in (adir / "titulos.md").read_text()


def test_promote_and_rollback(home, adir):
    old = (adir / "titulos.md").read_text()
    m = _cand(adir)
    prompts.evaluate(m["id"], "avaliador-independente", "tecnica", {"ok": 0.5}, {"ok": 0.9}, ["a", "b", "c"], "ok")
    d = prompts.decide(m["id"], "jarvis", adir=adir)
    assert d["decisao"] == "APROVADO" and "40–60" in (adir / "titulos.md").read_text()
    assert any(h["classe"] == "production" for h in prompts.history("titulos"))
    prompts.rollback("titulos", adir=adir)
    assert (adir / "titulos.md").read_text() == old


def test_rejected_goes_to_rejected(home, adir):
    m = _cand(adir)
    prompts.evaluate(m["id"], "avaliador-independente", "tecnica", {"ok": 0.9}, {"ok": 0.5}, ["a", "b", "c"], "ok")
    assert prompts.decide(m["id"], "jarvis", adir=adir)["classe"] == "rejected"


def test_loop_stops_without_progress_and_on_repeat():
    spec = loops.LoopSpec("q", "nota ≥ 0.9", "nota", lambda v: v >= 0.9)
    vals = iter([0.5, 0.5, 0.95])
    r = loops.run(spec, lambda i, h: loops.Attempt(f"h{i}", next(vals)))
    assert r.status == "SEM_PROGRESSO" and len(r.tentativas) == 2
    r = loops.run(spec, lambda i, h: loops.Attempt("mesma", 0.1 * (i + 1)))
    assert r.status == "HIPOTESE_REPETIDA"
    r = loops.run(spec, lambda i, h: loops.Attempt(f"h{i}", 0.35 + 0.3 * i))
    assert r.status == "APROVADO" and len(r.tentativas) == 3
    r = loops.run(spec, lambda i, h: loops.Attempt(f"h{i}", 0.1, custo_brl=1.0))
    assert r.status == "LIMITE_CUSTO"  # orçamento padrão R$ 0
    assert len(loops.CYCLES) == 8


def test_workflow_levels_resume_approval_cancel(store):
    wf = Workflow("t", [Node("a", "x"), Node("b", "x", ["a"]), Node("c", "x", ["a"]),
                        Node("d", "x", ["b", "c"], aprovacao_humana=True)])
    assert wf.levels() == [["a"], ["b", "c"], ["d"]]
    calls = []

    def ex(n, ctx):
        calls.append(n.id)
        if n.id == "c" and calls.count("c") == 1:
            raise RuntimeError("falha transitória")
        return {n.id: True}

    r1 = wf.run(store, "r1", ex)
    assert r1["status"] == {"a": "COMPLETED", "b": "COMPLETED", "c": "FAILED", "d": "BLOCKED"}
    r2 = wf.run(store, "r1", ex)  # retomada: a e b não rodam de novo
    assert calls.count("a") == 1 and r2["status"]["c"] == "COMPLETED" and r2["status"]["d"] == "WAITING_APPROVAL"
    r3 = wf.run(store, "r1", ex, approved={"d"})
    assert r3["status"]["d"] == "COMPLETED"
    r4 = Workflow("t2", [Node("a", "x")]).run(store, "r", ex, cancel=lambda: True)
    assert r4["status"]["a"] == "CANCELLED"
    with pytest.raises(CycleError):
        Workflow("c", [Node("a", "x", ["b"]), Node("b", "x", ["a"])])


def test_roteiro_workflows_are_valid():
    assert roteiro_workflow("undefined", "bruto").levels()[0]
    assert roteiro_workflow("roblox", "original_3d").levels()[0]


def test_registry_43_roles_and_agent_files_exist():
    assert [r.n for r in ROLES] == list(range(1, 44))
    for name in subagents():
        f = AGENTS / f"{name}.md"
        assert f.exists(), name
        txt = f.read_text(encoding="utf-8")
        assert txt.startswith(f"---\nname: {name}\n") and "<!-- protegido -->" in txt
    assert len(ROTEIRO_ROLES) == 7


def test_commands_resolve():
    assert K.resolve("Hunter").comando.nome == "hunter"
    r = K.resolve("Hunter GTA")
    assert r.comando.handler == "hunter" and r.canal == "gta" and not r.detalhes
    assert K.resolve("Hunter detalhes").detalhes
    r = K.resolve("Próximo Hunter GTA")
    assert r.comando.nome == "proximo hunter" and r.canal == "gta"
    assert K.resolve("ROTEIRO").comando.nome == "roteiro"
    assert K.resolve("Produzir todos").comando.handler == "roteiro"
    assert K.resolve("Reverter atualização").comando.handler == "reverter"
    assert K.resolve("me ache um vídeo vencedor de gta").comando.nome == "hunter"
    r = K.resolve("pausar gta")
    assert r.comando.handler == "pausar" and r.canal == "gta"
    nomes = {c.nome for c in K.COMMANDS}
    assert len(nomes) == len(K.COMMANDS) >= 43


def test_viral_skills_wired_to_roteiro_roles():
    assert set(K.ROLE_SKILLS) <= set(ROTEIRO_ROLES)
    roteiro = next(c for c in K.COMMANDS if c.nome == "roteiro")
    assert set(K.VIRAL_SKILLS) <= set(roteiro.skills)
    for papel, skills in K.ROLE_SKILLS.items():
        txt = (AGENTS / f"{papel}.md").read_text(encoding="utf-8")
        assert all(f".claude/skills/{s}" in txt for s in skills), papel
    lock = (AGENTS.parents[1] / "scripts" / "install_skills.sh").read_text(encoding="utf-8")
    assert all(f"|skills/{s}|{s}|" in lock for s in K.VIRAL_SKILLS)
    assert "## Mentioning Vyral" in lock  # a seção de anúncio do produto pago é cortada na instalação
