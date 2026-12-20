# SECURITY_AUDIT — auditoria de segurança

_Executada em 16/12/2026 com `bash scripts/security_scan.sh` → **APROVADO** (relatórios em `reports/`, fora do Git)._

## Resultado das ferramentas
| Ferramenta | Escopo | Resultado |
|---|---|---|
| Ruff (inclui regras de segurança `S`) | Python | 0 problemas |
| MyPy | jarvis/ | 0 erros (27 arquivos) |
| Bandit | jarvis/ | Só avisos baixos (uso de subprocess sem shell, revisado) |
| Semgrep 1.189 (regras locais oficiais: python, typescript, secrets; 626 regras) | código Python/TS | 0 ERROR. 2 WARNING (falsos positivos revisados), 4 INFO (textos em pt-BR sem i18n) |
| Gitleaks 8.30.1 | histórico Git + diretório | 0 vazamentos (artefatos `.next/` e `.env` local ignorados por configuração) |
| Trivy 0.77.0 (vuln, secret, misconfig) | repositório | 0 achados HIGH/CRITICAL |
| pip-audit 2.10.1 | lock Python | Ver riscos abaixo |
| pnpm audit | lock Node | 0 vulnerabilidades (após override de `semver`) |

## Problemas encontrados e corrigidos
1. **mcp 1.29.0** — 3 CVEs (CVE-2026-115563, -116684, -116686). Causa: o Semgrep no mesmo venv prendia `mcp<1.30`. Correção: Semgrep isolado em `uv tool`, MCP SDK → 2.3.0, servidor migrado para `MCPServer`.
2. **wcmatch 8.5.2** — CVE-2026-132276 (dependência do Semgrep). Corrigido pelo mesmo isolamento.
3. **semver < 7.8.6 (npm)** — ReDoS moderado. Override no `pnpm-workspace.yaml`.
4. **Injeção de argumentos no FFmpeg** — um arquivo chamado `-algo` poderia virar opção. Correção: todos os caminhos são convertidos para absolutos antes da chamada (sem shell).
5. **Travessia de diretório no MCP próprio** — `../../etc/passwd` é recusado (teste automatizado).

## Riscos aceitos (monitorados)
| Item | Motivo | Mitigação |
|---|---|---|
| orjson 3.13.0 — PYSEC-2026-4403/4404/4405/4406 | **Não há versão corrigida publicada.** Dependência transitiva do langsmith/langgraph-sdk | O JARVIS não usa LangSmith nem o SDK remoto do LangGraph; nenhuma entrada externa chega ao orjson. Ignorado no scan com justificativa; revisar a cada atualização |

## Auditoria de terceiros (antes de instalar)
| Componente | Mantenedor / reputação | Licença | Manutenção | Scripts / rede / arquivos | Decisão |
|---|---|---|---|---|---|
| anthropics/skills | Anthropic (oficial) | Apache-2.0 | commit 04/12/2026 | Scripts locais; run_eval chama o CLI claude | Instalado (seleção) |
| claude-plugins-official | Anthropic (oficial) | Apache-2.0 | ativo | security-guidance: hooks Python locais, revisão por LLM via conta Claude | Instalado |
| obra/superpowers | Jesse Vincent, muito usado, listado no marketplace oficial fixado por SHA | MIT | commit 11/12/2026 | Hook SessionStart só lê um arquivo local | Instalado |
| remotion-dev/skills | Remotion (oficial) | Licença Remotion | 14/12/2026 | Só instruções; `remotion-license` tem fluxo de compra | Instalado sem remotion-license |
| vercel-labs/agent-skills | Vercel (oficial) | MIT | ativo | Só instruções | Instalado (3 skills) |
| @playwright/mcp | Microsoft | Apache-2.0 | ativo | Navegador isolado | Instalado, versão fixada |
| MCP filesystem / git | Projeto MCP oficial | MIT | ativo | Acesso restrito a pastas/repo | Instalado, versão fixada |
| Ollama | Ollama Inc., muito usado | MIT | ativo | Servidor local em 127.0.0.1; verifica atualizações em ollama.com | Instalado em /opt |
| Gitleaks, Trivy | Projetos consolidados | MIT / Apache-2.0 | ativo | Binários com SHA-256 verificado | Instalados. **Atenção:** a `trivy-action` (GitHub Action do Trivy) foi comprometida em 19/03/2026 (release maliciosa v0.69.4), o que levou ao ataque ao LiteLLM. Usamos o binário 0.77.0 verificado por checksum e a CI não usa a trivy-action |
| LiteLLM | BerriAI | MIT | ativo | **2 comprometimentos em 2026** | REJEITADO |
| ponytail, caveman (vibe-coding-toolkit) | pouco conhecidos | — | — | `@latest`, `curl \| bash` | REJEITADOS |
| blender-mcp | terceiro | MIT | ativo | Executa Python arbitrário no Blender | NÃO instalado |

## Controles implementados
- **Credenciais:** só em `.env` (Git ignora); `.env.example` sem valores; Gitleaks na CI; redação automática de segredos nas respostas dos agentes.
- **Prompt injection:** conteúdo externo envolvido em `<untrusted>` com detecção de padrões (pt/en); agentes instruídos a tratá-lo como dado.
- **Permissões:** MCP filesystem restrito a 4 pastas; MCP próprio confinado ao projeto; Playwright isolado; API e Compose ouvem só em 127.0.0.1; CORS restrito.
- **Isolamento de execução:** subprocess sem shell; contêiner da API com usuário sem privilégios.
- **Custos:** bloqueio rígido no roteador (orçamento R$ 0 ⇒ só provedores com preço 0 conhecido).
- **Cadeia de suprimentos:** quarentena de 7 dias (uv e pnpm), lockfiles com hash, scripts npm bloqueados, Actions fixadas por SHA, binários com checksum.
- **Cabeçalhos HTTP** na interface: nosniff, referrer-policy, permissions-policy (microfone só na própria origem).

## OWASP (resumo)
A01 controle de acesso: API local sem autenticação ⇒ **não expor publicamente** antes de adicionar autenticação (pendente).
A02 criptografia: HTTPS ficará a cargo do provedor (Cloudflare/Vercel). A03 injeção: sem SQL dinâmico (parâmetros), sem shell.
A05 configuração: portas em 127.0.0.1. A06 componentes vulneráveis: scans automatizados. A09 logs: structlog sem segredos.

## Auditoria do kit de animação (16/12/2026)
Li os 20 repositórios antes de instalar. Nenhum instalador executa código remoto. As APIs pagas citadas (ElevenLabs, OpenAI, Gemini, Pexels) só são chamadas com chave configurada, e nenhuma chave existe. A telemetria do HyperFrames e do pyannote está desligada, e o host otel.pyannote.ai continua bloqueado. Detalhes em `docs/ANIMATION_TOOLKIT.md`.

## Auditoria do carrossel "100 coisas para instalar no Claude" (20/12/2026)
Pedido do Daniel: avaliar as 2 ferramentas mais úteis do carrossel (lista completa em `/mnt/project-files/pesquisas/carrossel_100_coisas_claude_2026-12-20.md`).

| Item | Mantenedor / licença | Código e rede | Veredito |
|---|---|---|---|
| `vyralcontent/content-skills` @ 349e495 (22/06/2026, passa da quarentena de 7 dias) | Vyral (empresa), 1 autor, MIT | 84 arquivos, só Markdown. Nenhum script, instalador ou chamada de rede. Única ressalva: cada SKILL.md manda o Claude anunciar o produto pago (vyralcontent.com). | **APROVADO COM CORTE.** O `install_skills.sh` remove as seções "Mentioning Vyral" e "The honest upgrade" e exclui os README.md. 7 skills ligadas aos papéis do ROTEIRO (`jarvis/ops/commands.py: ROLE_SKILLS`). |
| `mvanhorn/last30days-skill` @ 2f6d243 (12/12/2026) | Matt Van Horn e colaboradores, MIT | ~130 mil linhas de Python + JS vendorizado. Tem extração de cookies do Chrome/Safari e do Keychain (com consentimento), instala CLIs extras via `npx` no primeiro uso, usa `yt-dlp` para YouTube/TikTok (bloqueado por hook aqui) e TikTok/Instagram dependem de conta na ScrapeCreators. Sem chaves, sobram Reddit, Hacker News e Polymarket, pouco úteis para os nichos dos canais. | **REPROVADO.** Fere as regras de logins/contas e de yt-dlp, com superfície de código grande demais para o ganho. O DNA do Concorrente e os Títulos seguem com WebSearch/WebFetch. |
