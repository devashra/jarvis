# _JARVIS — índice operacional (carregue só o que o pedido precisa)

| Preciso de… | Abra |
|---|---|
| Regras e contexto da empresa | `VIANA_CONTEXT.md` |
| Onde paramos / próxima ação | `PROJECT_STATE.md` (arquivo de retomada) |
| Como rodar cada comando | `OPERATIONS.md` |
| Quem faz o quê (43 papéis) | `AGENT_REGISTRY.md` |
| Ferramentas e as 9 integrações | `TOOL_REGISTRY.md` |
| Por que decidimos X | `DECISIONS.md` |
| O que mudou | `CHANGELOG.md` |
| Aprendizados validados | `LESSONS_LEARNED.md` |
| Configuração anterior (reversão) | `backups/2026-12-19-pre-prompt-god/` + marco Git `pre-prompt-god` |

Pastas: `prompts/` (candidatas, experimentais, rejeitadas, arquivadas; produção = `.claude/agents/`),
`memory/` (global, canais, agentes, lições), `evaluations/`, `experiments/`, `reports/`, `benchmarks/`, `integrations/`.
Dados de execução (não versionados): `state/tasks.db`, `logs/*.jsonl`.
Fonte única por categoria: quantidades e pastas = `config/channels/*.toml`; papéis = `jarvis/ops/registry.py`;
estado = `state/tasks.db`; regras permanentes = `CLAUDE.md`.
