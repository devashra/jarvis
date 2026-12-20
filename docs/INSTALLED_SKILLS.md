# INSTALLED_SKILLS — Agent Skills do projeto (`.claude/skills/`)

Formato oficial Agent Skills (pasta + `SKILL.md` com `name`/`description`). Funcionam no Claude Code e em
outros agentes compatíveis com o padrão (agentskills.io). Total: **66 skills** (29 de terceiros auditados + 37 personalizadas).
Além delas, os plugins (ver INSTALLED_PLUGINS.md) trazem suas próprias skills (ex.: 14 do Superpowers).

## 1. Oficiais da Anthropic — `anthropics/skills` @ c82f95b (04/12/2026), Apache-2.0
| Skill | Finalidade | Status |
|---|---|---|
| docx, pdf, pptx, xlsx | Documentos, PDFs, apresentações, planilhas | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| mcp-builder | Desenvolvimento de servidores MCP | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| webapp-testing | Testes de aplicações web com Playwright | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| web-artifacts-builder | Aplicações web (React/Tailwind/shadcn) | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| algorithmic-art | Arte programática (p5.js) | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| canvas-design | Design visual / pôsteres | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| theme-factory | Temas visuais para artefatos | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| internal-comms | Comunicação empresarial | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| doc-coauthoring | Relatórios e documentos profissionais | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| claude-api | Referência da API Claude / SDK | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| skill-creator, frontend-design | Vêm pelos plugins oficiais (não duplicados) | ver plugins |

Não instaladas: brand-guidelines (identidade da Anthropic), slack-gif-creator, academy-guide, discernment-nudge (fora do escopo).
Auditoria: scripts só locais; `skill-creator/run_eval.py` chama o CLI `claude` (consome cota quando usado).

## 2. Remotion — `remotion-dev/skills` @ 5aa7ec5 (14/12/2026), v4.0.550
remotion-best-practices, remotion-create, remotion-markup, remotion-captions, remotion-render, remotion-studio,
remotion-elements, remotion-interactivity, remotion-maps, remotion-multimedia, remotion-saas, remotion-docs, remotion-upgrade
— **13 skills**, status INSTALADO, AGUARDANDO CONFIGURAÇÃO (o fluxo que elas descrevem foi exercitado nos testes de renderização).
**Excluída: remotion-license** — contém fluxo de compra de licença via Stripe; removida para respeitar o orçamento R$ 0.
Licença do Remotion: gratuita para indivíduos e empresas com até 3 pessoas (ver COST_CONTROL.md).

## 3. Vercel — `vercel-labs/agent-skills`, MIT
react-best-practices, web-design-guidelines, composition-patterns — INSTALADO, AGUARDANDO CONFIGURAÇÃO.
Não instaladas: deploy-to-vercel, vercel-cli-with-tokens (exigem conta/token; Hobby é só uso não comercial).

## 4. Personalizadas `jarvis-*` — v0.1.0 (geradas por `scripts/build_skills.py`, validadas com `quick_validate.py` oficial: 37/37 válidas)
Status descreve **o que a skill orquestra**, não uma integração externa:
- **OPERACIONAL (24):** orchestrator, agent-manager, memory-manager, model-router, security-auditor, cost-controller,
  ui-designer, video-producer, video-editor, smart-clipping, motion-designer, science-video-creator, scriptwriter,
  storyboard-creator, caption-designer, video-quality-auditor, social-media-strategist, content-compliance,
  copyright-auditor, business-intelligence, financial-controller, report-generator, system-tester, continuous-improvement
- **PARCIAL (7):** cloud-architect, voice-assistant, 3d-animator, science-researcher, trend-researcher, product-researcher, crm-manager
- **PREPARADO — depende de autenticação/aprovação das plataformas (6):** tiktok-analytics, tiktok-manager, youtube-manager,
  instagram-manager, comment-manager, tiktok-shop

Cada `SKILL.md` traz: status, dependências faltantes, procedimento, comandos, critérios de qualidade, exemplos e regras permanentes.

## Equivalências pedidas → implementação
| Pedido | Implementação |
|---|---|
| Superpowers, TDD, Systematic Debugging, Code Review | plugin superpowers + code-review + pr-review-toolkit |
| Code Simplification | plugin code-simplifier |
| Architecture Design | plugin feature-dev (code-architect) + jarvis-cloud-architect |
| API Development | sem skill oficial específica; coberto pelo padrão FastAPI do projeto (jarvis/api), feature-dev e mcp-builder |
| Database Design, Performance, Accessibility, UI/UX | web-design-guidelines, react-best-practices, frontend-design, jarvis-ui-designer |
| Documentação/Revisão automatizada | doc-coauthoring, code-review, CI do GitHub |
| Auditoria de dependências | jarvis-security-auditor + `scripts/security_scan.sh` |
| Three.js Skills, Manim Skills | sem pacote oficial confiável → cobertos por remotion-markup (3D) e jarvis-3d-animator / jarvis-science-video-creator |

## Atualizar / remover
Terceiros: clonar o repositório na nova versão fixada, auditar o diff, copiar a pasta. Personalizadas: editar
`scripts/skills_catalog.py` e rodar `uv run python scripts/build_skills.py`. Remover: apagar a pasta em `.claude/skills/`.

## Kit de animação (adicionado em 16/12/2026)
51 skills de terceiros instaladas por `scripts/install_skills.sh`, cada uma fixada num commit auditado e fora do git (são baixadas na instalação): reanimate, motion-design, motionmaxxing, cinetic, cinetic-studio, huashu-art-motion, anidoodle, find-skills, 7 do HyperFrames, mg-styles-15, 28 `blender-*` e 7 `viral-*` (vyralcontent/content-skills, auditadas em 20/12/2026, ver `docs/SECURITY_AUDIT.md`). Detalhes, auditoria e status em `docs/ANIMATION_TOOLKIT.md`.
