# Registro de agentes — 43 papéis (fonte: `jarvis/ops/registry.py`)

Os papéis descrevem responsabilidades. Só os marcados **subagente** abrem um contexto de IA separado
(`.claude/agents/<nome>.md`, carregado sob demanda); **código** roda sem tokens; **skill** é carregada quando o pedido pede;
**sessão** é a conversa principal do Claude Code (JARVIS). Nunca ficam todos ativos ao mesmo tempo.

Os 7 papéis fixos do ROTEIRO (subagentes separados a cada leva): `dna-concorrente`, `titulos`, `construtor-de-ganchos`, `ghostwriter`, `thumbnails`, `identidade-do-canal`, `seo-palavras-chave`.

| # | Papel | Departamento | Tipo | Implementação | Modelo |
|---|---|---|---|---|---|
| 1 | JARVIS Master (CEO) | Diretoria | sessao | `CLAUDE.md + jarvis/ops/commands.py` | — |
| 2 | Operations Manager (COO) | Diretoria | codigo | `jarvis/ops/state.py + jarvis/ops/workflow.py` | — |
| 3 | Technology Director (CTO) | Diretoria | sessao | `CLAUDE.md (arquitetura) + _JARVIS/DECISIONS.md` | — |
| 4 | Trend Researcher | Inteligência de mercado | skill | `jarvis-trend-researcher` | — |
| 5 | Competitor Analyst | Inteligência de mercado | subagente | `dna-concorrente` | sonnet |
| 6 | Content Strategist | Inteligência de mercado | skill | `jarvis-social-media-strategist` | — |
| 7 | Creative Director | Criativo | subagente | `identidade-do-canal` | sonnet |
| 8 | Scriptwriter | Criativo | subagente | `ghostwriter` | sonnet |
| 9 | Graphic Designer | Criativo | subagente | `thumbnails` | sonnet |
| 10 | Blender 3D Specialist | Criativo | subagente | `especialista-3d` | sonnet |
| 11 | Video Editor | Criativo | skill | `jarvis-video-editor + jarvis-smart-clipping + jarvis-video-producer` | — |
| 12 | Audio Engineer | Criativo | codigo | `jarvis/media/audio.py + jarvis/media/tts.py` | — |
| 13 | Subtitle Specialist | Criativo | skill | `jarvis-caption-designer (+ jarvis/media/transcribe.py)` | — |
| 14 | SEO Specialist | Marketing | subagente | `seo-palavras-chave` | haiku |
| 15 | Growth Specialist | Marketing | skill | `jarvis-social-media-strategist` | — |
| 16 | Monetization Specialist | Marketing | skill | `jarvis-content-compliance (regras de monetização)` | — |
| 17 | Publishing Manager | Marketing | codigo | `jarvis/ops/roteiro.py (validate_delivery) — nunca publica` | — |
| 18 | Data Analyst | Dados | subagente | `analista-de-dados` | sonnet |
| 19 | Audience Behavior Analyst | Dados | subagente | `analista-de-dados` | sonnet |
| 20 | Experimentation Specialist | Dados | subagente | `avaliador-independente` | haiku |
| 21 | Quality Assurance | Qualidade | subagente | `quality-auditor` | haiku |
| 22 | Compliance Specialist | Qualidade | subagente | `compliance-auditor` | sonnet |
| 23 | Software Engineer | Engenharia | sessao | `sessão principal + superpowers (TDD, debugging)` | — |
| 24 | Technology Scout | Engenharia | subagente | `tech-scout` | sonnet |
| 25 | Prompt Engineer | Engenharia | subagente | `engenheiro-de-melhorias` | sonnet |
| 26 | Context and Memory Engineer | Engenharia | codigo | `jarvis/memory/store.py + _JARVIS/memory/` | — |
| 27 | Loop Optimization Engineer | Engenharia | codigo | `jarvis/ops/loops.py` | — |
| 28 | Self-Improvement Engineer | Engenharia | subagente | `engenheiro-de-melhorias` | sonnet |
| 29 | Token and Cost Optimizer | Engenharia | codigo | `jarvis/cost.py + jarvis/ops/hardware.py` | — |
| 30 | OpenAI Specialist | Engenharia | subagente | `especialista-openai` | haiku |
| 31 | Expansion Manager | Portfólio | skill | `jarvis-social-media-strategist (sob pedido)` | — |
| 32 | Niche Hunter | Portfólio | skill | `jarvis-trend-researcher (sob pedido)` | — |
| 33 | Channel Architect | Portfólio | codigo | `jarvis/ops/channels.py (perfis em config/channels/)` | — |
| 34 | Portfolio Manager | Portfólio | subagente | `analista-de-dados` | sonnet |
| 35 | Resource Allocator | Portfólio | codigo | `jarvis/ops/hardware.py (vagas de render)` | — |
| 36 | Knowledge Transfer | Portfólio | codigo | `_JARVIS/LESSONS_LEARNED.md + jarvis/ops/prompts.py` | — |
| 37 | Profitability Analyst | Portfólio | skill | `jarvis-financial-controller` | — |
| 38 | Digital Expansion & Account Manager | Portfólio | sessao | `só prepara; contas e logins são do Daniel` | — |
| 39 | Content Hunter | Descoberta | codigo | `jarvis/ops/hunter.py + jarvis/ops/youtube_source.py` | — |
| 40 | Virality Analyst | Descoberta | codigo | `jarvis/ops/hunter.py (score)` | — |
| 41 | Content Acquisition — recebimento manual | Descoberta | codigo | `jarvis/ops/intake.py` | — |
| 42 | Highlight Detector | Descoberta | subagente | `detector-de-destaques` | sonnet |
| 43 | Originality Auditor | Descoberta | subagente | `compliance-auditor` | sonnet |

Avaliador independente (`avaliador-independente`) e `engenheiro-de-melhorias` nunca são o mesmo agente numa decisão de prompt.
