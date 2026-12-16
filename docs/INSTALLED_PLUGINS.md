# INSTALLED_PLUGINS — Plugins do Claude Code (escopo do projeto)

Instalados com `claude plugin install <nome>@claude-plugins-official --scope project` e declarados em
`.claude/settings.json` (quem abrir o projeto recebe a oferta de instalar os mesmos).
Marketplace: `anthropics/claude-plugins-official` (oficial da Anthropic).

**Status geral:** INSTALADO e HABILITADO (`claude plugin list` = enabled). O comportamento dentro de uma sessão
interativa do Claude Code não foi exercitado aqui para não consumir a sua conta; por isso nenhum plugin está marcado como OPERACIONAL.

| Plugin | Versão | Origem / Licença | Finalidade | Permissões e riscos | Status |
|---|---|---|---|---|---|
| superpowers | 7.0.2 | obra/superpowers (fixado por SHA no marketplace) / MIT | TDD, depuração sistemática, planos, revisão, subagentes | Hook SessionStart só lê um arquivo local | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| frontend-design | 1.1.1 | Anthropic / Apache-2.0 | Design de interfaces de alta qualidade | Só instruções | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| context7 | 03ee161 | Upstash (MCP remoto `mcp.context7.com`) | Documentação atualizada de bibliotecas | Envia nomes de bibliotecas/consultas ao serviço; plano gratuito com limite; chave opcional | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| security-guidance | 2.0.27 | Anthropic / Apache-2.0 | Alertas de segurança em edições e revisão de commits | Hooks executam Python local; a revisão por LLM usa a autenticação do Claude Code (consome sua cota) | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| plugin-dev | 0.1.2 | Anthropic | Criar plugins, hooks, comandos | Só instruções/agentes | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| agent-sdk-dev | 1.0.1 | Anthropic | Criar apps com Claude Agent SDK | Só instruções/agentes | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| skill-creator | 03ee161 | Anthropic | Criar e avaliar Skills | Scripts locais de avaliação | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| code-review | 1.0.1 | Anthropic | Revisão de código | Só comando | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| code-simplifier | 1.0.0 | Anthropic | Simplificação de código | Só agente | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| pr-review-toolkit | 1.0.1 | Anthropic | Revisão de PR (testes, tipos, falhas silenciosas) | Só agentes | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| feature-dev | 1.0.1 | Anthropic | Arquitetura e desenvolvimento guiado de funcionalidades | Só agentes | INSTALADO, AGUARDANDO CONFIGURAÇÃO |
| mcp-server-dev | 03ee161 | Anthropic | Criar servidores MCP | Só instruções | INSTALADO, AGUARDANDO CONFIGURAÇÃO |

## Avaliados e NÃO instalados
| Plugin | Motivo |
|---|---|
| playwright (plugin) | Usa `@playwright/mcp@latest` (versão não fixada). Substituído por MCP fixado em `.mcp.json` (0.0.86). |
| claude-security | Redundante com security-guidance + Semgrep/Trivy/Gitleaks; pode ser adicionado depois. |
| vercel, supabase, github (plugins) | Exigem autenticação; MCPs equivalentes preparados e desativados em `config/mcp.disabled.json`. |
| ponytail, caveman e outros do vibe-coding-toolkit | Terceiros pouco conhecidos, instalados via `@latest`/`curl \| bash`; reprovados na auditoria. |

## Atualizar / desinstalar
```bash
claude plugin marketplace update claude-plugins-official
claude plugin update <nome>@claude-plugins-official --scope project
claude plugin uninstall <nome>@claude-plugins-official --scope project
```
Custos futuros: nenhum pelos plugins. context7 tem plano pago opcional; security-guidance consome cota do Claude.
