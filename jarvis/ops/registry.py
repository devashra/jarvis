"""Catálogo dos 43 especialistas (Prompt GOD seção 06) e de como cada um é implementado.

tipo: "subagente" = .claude/agents/<impl>.md (contexto de IA separado, aberto só quando preciso)
      "skill"     = .claude/skills/<impl> (carregada sob demanda)
      "codigo"    = módulo determinístico em jarvis/ (zero tokens)
      "sessao"    = a própria sessão principal do Claude Code (JARVIS)
Os papéis descrevem responsabilidades; não existem 43 IAs ativas ao mesmo tempo.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Role:
    n: int
    nome: str
    depto: str
    tipo: str
    impl: str
    modelo: str = ""


ROLES: list[Role] = [
    Role(1, "JARVIS Master (CEO)", "Diretoria", "sessao", "CLAUDE.md + jarvis/ops/commands.py"),
    Role(2, "Operations Manager (COO)", "Diretoria", "codigo", "jarvis/ops/state.py + jarvis/ops/workflow.py"),
    Role(3, "Technology Director (CTO)", "Diretoria", "sessao", "CLAUDE.md (arquitetura) + _JARVIS/DECISIONS.md"),
    Role(4, "Trend Researcher", "Inteligência de mercado", "skill", "jarvis-trend-researcher"),
    Role(5, "Competitor Analyst", "Inteligência de mercado", "subagente", "dna-concorrente", "sonnet"),
    Role(6, "Content Strategist", "Inteligência de mercado", "skill", "jarvis-social-media-strategist"),
    Role(7, "Creative Director", "Criativo", "subagente", "identidade-do-canal", "sonnet"),
    Role(8, "Scriptwriter", "Criativo", "subagente", "ghostwriter", "sonnet"),
    Role(9, "Graphic Designer", "Criativo", "subagente", "thumbnails", "sonnet"),
    Role(10, "Blender 3D Specialist", "Criativo", "subagente", "especialista-3d", "sonnet"),
    Role(11, "Video Editor", "Criativo", "skill", 
         "jarvis-video-editor + jarvis-smart-clipping + jarvis-video-producer"),
    Role(12, "Audio Engineer", "Criativo", "codigo", "jarvis/media/audio.py + jarvis/media/tts.py"),
    Role(13, "Subtitle Specialist", "Criativo", "skill", "jarvis-caption-designer (+ jarvis/media/transcribe.py)"),
    Role(14, "SEO Specialist", "Marketing", "subagente", "seo-palavras-chave", "haiku"),
    Role(15, "Growth Specialist", "Marketing", "skill", "jarvis-social-media-strategist"),
    Role(16, "Monetization Specialist", "Marketing", "skill", "jarvis-content-compliance (regras de monetização)"),
    Role(17, "Publishing Manager", "Marketing", "codigo", "jarvis/ops/roteiro.py (validate_delivery) — nunca publica"),
    Role(18, "Data Analyst", "Dados", "subagente", "analista-de-dados", "sonnet"),
    Role(19, "Audience Behavior Analyst", "Dados", "subagente", "analista-de-dados", "sonnet"),
    Role(20, "Experimentation Specialist", "Dados", "subagente", "avaliador-independente", "haiku"),
    Role(21, "Quality Assurance", "Qualidade", "subagente", "quality-auditor", "haiku"),
    Role(22, "Compliance Specialist", "Qualidade", "subagente", "compliance-auditor", "sonnet"),
    Role(23, "Software Engineer", "Engenharia", "sessao", "sessão principal + superpowers (TDD, debugging)"),
    Role(24, "Technology Scout", "Engenharia", "subagente", "tech-scout", "sonnet"),
    Role(25, "Prompt Engineer", "Engenharia", "subagente", "engenheiro-de-melhorias", "sonnet"),
    Role(26, "Context and Memory Engineer", "Engenharia", "codigo", "jarvis/memory/store.py + _JARVIS/memory/"),
    Role(27, "Loop Optimization Engineer", "Engenharia", "codigo", "jarvis/ops/loops.py"),
    Role(28, "Self-Improvement Engineer", "Engenharia", "subagente", "engenheiro-de-melhorias", "sonnet"),
    Role(29, "Token and Cost Optimizer", "Engenharia", "codigo", "jarvis/cost.py + jarvis/ops/hardware.py"),
    Role(30, "OpenAI Specialist", "Engenharia", "subagente", "especialista-openai", "haiku"),
    Role(31, "Expansion Manager", "Portfólio", "skill", "jarvis-social-media-strategist (sob pedido)"),
    Role(32, "Niche Hunter", "Portfólio", "skill", "jarvis-trend-researcher (sob pedido)"),
    Role(33, "Channel Architect", "Portfólio", "codigo", "jarvis/ops/channels.py (perfis em config/channels/)"),
    Role(34, "Portfolio Manager", "Portfólio", "subagente", "analista-de-dados", "sonnet"),
    Role(35, "Resource Allocator", "Portfólio", "codigo", "jarvis/ops/hardware.py (vagas de render)"),
    Role(36, "Knowledge Transfer", "Portfólio", "codigo", "_JARVIS/LESSONS_LEARNED.md + jarvis/ops/prompts.py"),
    Role(37, "Profitability Analyst", "Portfólio", "skill", "jarvis-financial-controller"),
    Role(38, "Digital Expansion & Account Manager", "Portfólio", "sessao", "só prepara; contas e logins são do Daniel"),
    Role(39, "Content Hunter", "Descoberta", "codigo", "jarvis/ops/hunter.py + jarvis/ops/youtube_source.py"),
    Role(40, "Virality Analyst", "Descoberta", "codigo", "jarvis/ops/hunter.py (score)"),
    Role(41, "Content Acquisition — recebimento manual", "Descoberta", "codigo", "jarvis/ops/intake.py"),
    Role(42, "Highlight Detector", "Descoberta", "subagente", "detector-de-destaques", "sonnet"),
    Role(43, "Originality Auditor", "Descoberta", "subagente", "compliance-auditor", "sonnet"),
]

# Os 7 papéis fixos do ROTEIRO (instrução do projeto): cada um é um subagente separado.
ROTEIRO_ROLES = ["dna-concorrente", "titulos", "construtor-de-ganchos", "ghostwriter", "thumbnails",
                 "identidade-do-canal", "seo-palavras-chave"]


def subagents() -> set[str]:
    return {r.impl for r in ROLES if r.tipo == "subagente"} | set(ROTEIRO_ROLES) | {"avaliador-independente"}
