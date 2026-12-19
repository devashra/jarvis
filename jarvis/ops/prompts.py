"""Biblioteca de prompts versionados + padrão Evaluator-Optimizer (Prompt GOD seção 07).

- Produção = o arquivo .claude/agents/<agente>.md (o que o Claude Code realmente carrega).
- Candidatos/experimentais/rejeitados/arquivados ficam em _JARVIS/prompts/<classe>/<agente>/<id>.md + .json.
- Guardas: o criador não aprova sozinho; não se promove com base em uma única fonte; o frontmatter
  (ferramentas, modelo) e os blocos <!-- protegido --> não podem mudar (permissões, limites,
  segurança e critérios de aprovação ficam fora do alcance do próprio agente).
- Avaliação técnica (imediata) é separada da avaliação de desempenho (depende da audiência).
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
import uuid
from pathlib import Path

from jarvis.ops import ROOT, jarvis_home

CLASSES = ("production", "candidates", "experimental", "rejected", "archived")
MIN_SOURCES = 3
_PROT = re.compile(r"<!-- protegido -->.*?<!-- /protegido -->", re.S)
_FM = re.compile(r"\A---\n.*?\n---\n", re.S)


class PromptGuardError(RuntimeError):
    pass


def agents_dir() -> Path:
    return ROOT / ".claude" / "agents"


def lib_dir() -> Path:
    d = jarvis_home() / "prompts"
    for c in CLASSES:
        (d / c).mkdir(parents=True, exist_ok=True)
    return d


def _h(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def protected_parts(text: str) -> list[str]:
    fm = _FM.match(text)
    return ([fm.group(0)] if fm else []) + _PROT.findall(text)


def production_text(agent: str, adir: Path | None = None) -> str:
    return ((adir or agents_dir()) / f"{agent}.md").read_text(encoding="utf-8")


def _write_meta(path: Path, meta: dict) -> None:
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def _find(cid: str) -> tuple[str, Path]:
    for c in CLASSES:
        for p in (lib_dir() / c).glob(f"*/{cid}.json"):
            return c, p
    raise KeyError(cid)


def propose(agent: str, text: str, creator: str, problem: str, evidence: list[str], hypothesis: str,
            changes: str, channel: str = "*", kind: str = "candidates", adir: Path | None = None) -> dict:
    """Cria uma versão candidata. Recusa alterações em partes protegidas."""
    if kind not in ("candidates", "experimental"):
        raise ValueError("kind deve ser candidates ou experimental")
    cur = production_text(agent, adir)
    if protected_parts(cur) != protected_parts(text):
        raise PromptGuardError("a candidata altera frontmatter (ferramentas/modelo) ou bloco protegido")
    if not evidence:
        raise PromptGuardError("toda candidata precisa de evidência")
    cid = f"p_{time.strftime('%Y%m%d')}_{uuid.uuid4().hex[:6]}"
    d = lib_dir() / kind / agent
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{cid}.md").write_text(text, encoding="utf-8")
    meta = {
        "id": cid, "agente": agent, "canal": channel, "classe": kind, "criador": creator,
        "versao_anterior": _h(cur), "versao_candidata": _h(text), "problema": problem, "evidencia": evidence,
        "hipotese": hypothesis, "alteracoes": changes, "metricas_antes": None, "metricas_depois": None,
        "custo_tokens": None, "avaliacao": None, "decisao": "PENDENTE", "motivo": "", "data": time.strftime("%Y-%m-%d"),
        "reversao": f"python -m jarvis.cli ops reverter-prompt {agent}",
    }
    _write_meta(d / f"{cid}.json", meta)
    return meta


def evaluate(cid: str, evaluator: str, tipo: str, metrics_before: dict, metrics_after: dict, sources: list[str],
             primary: str, higher_is_better: bool = True, min_gain: float = 0.0, tokens: int | None = None) -> dict:
    """Avaliação independente. tipo = 'tecnica' (imediata) ou 'desempenho' (audiência real)."""
    if tipo not in ("tecnica", "desempenho"):
        raise ValueError("tipo deve ser tecnica ou desempenho")
    _, mp = _find(cid)
    meta = json.loads(mp.read_text(encoding="utf-8"))
    if evaluator == meta["criador"]:
        raise PromptGuardError("o criador da melhoria não pode ser o avaliador")
    uniq = sorted(set(sources))
    b, a = metrics_before.get(primary), metrics_after.get(primary)
    motivo = ""
    if len(uniq) < MIN_SOURCES:
        res, motivo = "AMOSTRA_INSUFICIENTE", f"{len(uniq)} fonte(s) independente(s) < {MIN_SOURCES}; mantém a estável"
    elif a is None or b is None:
        res, motivo = "AMOSTRA_INSUFICIENTE", f"métrica principal '{primary}' ausente"
    else:
        gain = (a - b) if higher_is_better else (b - a)
        res = "APROVADO" if gain > min_gain else "REPROVADO"
        motivo = f"{primary}: {b} → {a} (ganho {gain:+.4g}, mínimo {min_gain})"
    meta.update(metricas_antes=metrics_before, metricas_depois=metrics_after, custo_tokens=tokens,
                avaliacao={"avaliador": evaluator, "tipo": tipo, "fontes": uniq, "metrica": primary,
                           "resultado": res, "motivo": motivo})
    _write_meta(mp, meta)
    return meta


def decide(cid: str, approver: str, adir: Path | None = None) -> dict:
    """Promove (APROVADO) ou rejeita (REPROVADO). Amostra insuficiente mantém a versão estável."""
    cls, mp = _find(cid)
    meta = json.loads(mp.read_text(encoding="utf-8"))
    ev = meta.get("avaliacao") or {}
    if approver == meta["criador"]:
        raise PromptGuardError("o criador não pode aprovar a própria melhoria")
    if not ev:
        raise PromptGuardError("sem avaliação independente")
    agent = meta["agente"]
    src_md = mp.with_suffix(".md")
    if ev["resultado"] == "APROVADO":
        if ev["tipo"] == "desempenho" or meta["classe"] == "candidates":
            prod = (adir or agents_dir()) / f"{agent}.md"
            cur = prod.read_text(encoding="utf-8")
            if _h(cur) != meta["versao_anterior"]:
                raise PromptGuardError("a produção mudou desde a proposta; reavalie")
            arch = lib_dir() / "archived" / agent
            arch.mkdir(parents=True, exist_ok=True)
            stamp = f"a_{time.strftime('%Y%m%d%H%M%S')}_{_h(cur)}"
            (arch / f"{stamp}.md").write_text(cur, encoding="utf-8")
            _write_meta(arch / f"{stamp}.json", {"id": stamp, "agente": agent, "classe": "archived",
                                                  "substituido_por": cid,
                                                  "data": time.strftime("%Y-%m-%d")})
            prod.write_text(src_md.read_text(encoding="utf-8"), encoding="utf-8")
            dest = "production"
        else:
            dest = cls
        meta.update(decisao="APROVADO", motivo=ev["motivo"], aprovador=approver)
    elif ev["resultado"] == "REPROVADO":
        dest = "rejected"
        meta.update(decisao="REJEITADO", motivo=ev["motivo"], aprovador=approver)
    else:
        meta.update(decisao="MANTIDA_ESTAVEL", motivo=ev["motivo"], aprovador=approver)
        dest = cls
    if dest != cls:
        d = lib_dir() / dest / agent
        d.mkdir(parents=True, exist_ok=True)
        meta["classe"] = dest
        shutil.move(str(src_md), d / src_md.name)
        mp.unlink()
        _write_meta(d / mp.name, meta)
    else:
        _write_meta(mp, meta)
    return meta


def rollback(agent: str, adir: Path | None = None) -> str:
    """Restaura a última versão arquivada do agente."""
    arch = sorted((lib_dir() / "archived" / agent).glob("a_*.md"))
    if not arch:
        raise KeyError(f"sem versão arquivada para {agent}")
    last = arch[-1]
    prod = (adir or agents_dir()) / f"{agent}.md"
    prod.write_text(last.read_text(encoding="utf-8"), encoding="utf-8")
    last.rename(last.with_suffix(".restored"))
    return last.name


def history(agent: str | None = None) -> list[dict]:
    out = []
    for c in CLASSES:
        for p in (lib_dir() / c).glob(f"{agent or '*'}/*.json"):
            out.append(json.loads(p.read_text(encoding="utf-8")))
    return sorted(out, key=lambda m: m.get("id", ""))
