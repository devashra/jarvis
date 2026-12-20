"""Comandos empresariais (Prompt GOD seção 17) + roteamento de linguagem natural.

Cada comando resolve para (a) um handler determinístico em código ou (b) uma rota:
quais subagentes/skills carregar. O roteamento é por regras (zero tokens); só a execução
criativa abre contexto de IA.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Command:
    nome: str
    handler: str = ""                       # nome do handler em jarvis/ops/cli_ops.py
    agentes: tuple[str, ...] = ()
    skills: tuple[str, ...] = ()
    descricao: str = ""
    sinonimos: tuple[str, ...] = field(default_factory=tuple)


R7 = ("dna-concorrente", "seo-palavras-chave", "titulos", "construtor-de-ganchos", "ghostwriter",
      "identidade-do-canal", "thumbnails")
VIDEO_SKILLS = ("motionmaxxing", "motion-design", "hyperframes", "jarvis-video-producer", "jarvis-caption-designer",
                "jarvis-smart-clipping", "jarvis-video-editor", "jarvis-video-quality-auditor",
                "jarvis-content-compliance", "jarvis-copyright-auditor")
# Skills de vídeo curto (vyralcontent/content-skills, auditadas em 20/12/2026) que cada papel do ROTEIRO lê.
ROLE_SKILLS: dict[str, tuple[str, ...]] = {
    "dna-concorrente": ("viral-short-form-ideas", "viral-tiktok-content", "viral-youtube-shorts"),
    "titulos": ("viral-hooks", "viral-youtube-shorts"),
    "construtor-de-ganchos": ("viral-hooks",),
    "ghostwriter": ("viral-short-form", "viral-tiktok-content", "viral-youtube-shorts"),
    "seo-palavras-chave": ("viral-captions-and-ctas",),
}
VIRAL_SKILLS = tuple(dict.fromkeys(s for ss in ROLE_SKILLS.values() for s in ss))

COMMANDS: list[Command] = [
    Command("roteiro", "roteiro", R7 + ("detector-de-destaques", "especialista-3d", "quality-auditor",
                                        "compliance-auditor"), VIDEO_SKILLS + VIRAL_SKILLS,
            "lote da rodada: Undefined 3+1, GTA 3, Roblox 3, Minecraft 1"),
    Command("produzir todos", "roteiro", descricao="mesmo contrato do ROTEIRO para todos os canais ativos"),
    Command("roteiro undefined", "roteiro", descricao="rodada só do Undefined"),
    Command("roteiro gta", "roteiro", descricao="rodada só do GTA (longo só sob pedido)"),
    Command("produzir", "roteiro", descricao="produção de um canal ou de todos"),
    Command("hunter detalhes", "hunter", descricao="vencedor com fonte, URL, autor, data, sinais e limitações"),
    Command("proximo hunter", "proximo_hunter", descricao="rejeita a escolha e mostra a próxima reserva"),
    Command("hunter undefined", "hunter", descricao="título original vencedor do Undefined"),
    Command("hunter gta", "hunter", descricao="título original vencedor do GTA"),
    Command("hunter", "hunter", descricao="um título original vencedor por canal (Undefined e GTA)",
            sinonimos=("ache um video", "achar video", "procure um video", "video vencedor")),
    Command("avaliar hunter", "", ("analista-de-dados", "engenheiro-de-melhorias", "avaliador-independente"),
            descricao="compara escolhas do Hunter com resultados reais dos cortes"),
    Command("analisar portfolio", "", ("analista-de-dados",), ("jarvis-financial-controller",)),
    Command("pesquisar nichos", "", (), ("jarvis-trend-researcher",)),
    Command("preparar canal piloto", "", (), ("jarvis-social-media-strategist",),
            "perfil local de teste em config/channels (teste = true); nenhuma conta real"),
    Command("avaliar rentabilidade", "", ("analista-de-dados",), ("jarvis-financial-controller",)),
    Command("status", "status", descricao="estado da empresa, tarefas e integrações",
            sinonimos=("como estamos", "situacao")),
    Command("agentes", "agentes", descricao="catálogo dos 43 papéis e implementação"),
    Command("analisar canais", "", ("analista-de-dados",), ("jarvis-tiktok-analytics",)),
    Command("pesquisar tendencias", "", (), ("jarvis-trend-researcher",)),
    Command("planejar semana", "", (), ("jarvis-social-media-strategist",)),
    Command("analisar concorrentes", "", ("dna-concorrente",)),
    Command("gerar roteiro", "", ("construtor-de-ganchos", "ghostwriter"),
            ("jarvis-scriptwriter", "viral-hooks", "viral-short-form")),
    Command("editar video", "", ("detector-de-destaques",), VIDEO_SKILLS),
    Command("criar animacao", "", ("especialista-3d",),
            ("jarvis-3d-animator", "jarvis-motion-designer", "hyperframes")),
    Command("gerar thumbnail", "", ("thumbnails",)),
    Command("gerar legendas", "", (), ("jarvis-caption-designer",)),
    Command("revisar producao", "validar", ("quality-auditor", "compliance-auditor")),
    Command("auditar qualidade", "validar", ("quality-auditor",), ("jarvis-video-quality-auditor",)),
    Command("analisar monetizacao", "", ("compliance-auditor",), ("jarvis-content-compliance",)),
    Command("consultar openai", "consultar_openai", ("especialista-openai",), sinonimos=("perguntar ao codex",)),
    Command("segunda opiniao", "consultar_openai", ("especialista-openai",)),
    Command("melhorar agentes", "evolucao", ("engenheiro-de-melhorias", "avaliador-independente")),
    Command("otimizar prompts", "evolucao", ("engenheiro-de-melhorias", "avaliador-independente")),
    Command("avaliar loops", "status", ("engenheiro-de-melhorias",)),
    Command("pesquisar tecnologias", "", ("tech-scout",)),
    Command("economizar tokens", "custos"),
    Command("mostrar memoria", "memoria"),
    Command("mostrar evolucao", "evolucao"),
    Command("relatorio diario", "status", ("analista-de-dados",), ("jarvis-report-generator",)),
    Command("relatorio semanal", "", ("analista-de-dados",), ("jarvis-report-generator",)),
    Command("pausar producao", "pausar", sinonimos=("pausar",)),
    Command("continuar producao", "continuar", sinonimos=("continuar", "retomar producao")),
    Command("recuperar tarefa", "recuperar"),
    Command("reverter atualizacao", "reverter"),
]


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", t).split())


CANAIS = {"undefined": "undefined", "gta": "gta", "roblox": "roblox", "minecraft": "minecraft"}


@dataclass
class Resolved:
    comando: Command | None
    canal: str | None
    resto: str
    detalhes: bool = False


def resolve(text: str) -> Resolved:
    """Comando exato (mais longo primeiro), depois sinônimos de linguagem natural."""
    t = norm(text)
    canal = next((v for k, v in CANAIS.items() if re.search(rf"\b{k}\b", t)), None)
    detalhes = "detalhe" in t
    for c in sorted(COMMANDS, key=lambda c: -len(c.nome)):
        if t == c.nome or t.startswith(c.nome + " "):
            return Resolved(c, canal, t[len(c.nome):].strip(), detalhes)
    for c in COMMANDS:
        if any(s in t for s in c.sinonimos):
            return Resolved(c, canal, t, detalhes)
    if t.startswith("proximo") and "hunter" in t:
        return Resolved(_by("proximo hunter"), canal, t, False)
    return Resolved(None, canal, t, detalhes)


def _by(nome: str) -> Command:
    return next(c for c in COMMANDS if c.nome == nome)
