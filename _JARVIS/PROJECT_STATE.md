# PROJECT_STATE — arquivo de retomada (atualize ao fim de cada etapa)

- **Objetivo atual:** Prompt GOD v2.0 implementado como camada operacional do JARVIS; próximo passo é o primeiro lote real no PC.
- **Fase atual:** 01–14 entregues na nuvem com testes; dependências do PC e de autorizações listadas abaixo.
- **Última ação concluída (19/12/2026):** `jarvis/ops/` + 16 subagentes + hook + painel + docs; 58 testes passando.
- **Arquivos modificados:** `jarvis/ops/*` (novo), `jarvis/api/ops_routes.py`, `jarvis/api/painel.html`, `jarvis/api/server.py`,
  `jarvis/cli.py`, `config/channels/*.toml`, `.claude/agents/*`, `.claude/hooks/bloquear_downloads.py`, `.claude/settings.json`,
  `_JARVIS/*`, `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `tests/ops/*`.
- **Testes realizados:** `pytest tests --ignore=tests/test_media.py --ignore=tests/test_reframe.py` → 58 passaram, 1 pulado
  (os 2 arquivos ignorados precisam do grupo `video`, não instalado nesta sessão; não foram alterados).
  Teste de ponta a ponta com pasta **de teste** (`TESTE Videos Claude`, bruto sintético de 700 s): 1ª passada 4/11 planejados
  (Undefined e GTA em WAITING_INPUT), 2ª passada com bruto estável 8/11, 3ª passada sem duplicar; painel conferido por captura.
  Validação nas entregas reais: Roblox 19/12 e Minecraft parte 3 aprovados; Undefined 17/12 reprovado (cortes de 68 s e 61 s,
  longo 6:08); longo do Undefined 19/12 com 7:42,8 (não cumpre 08:00 ± 1 quadro).
- **Pendências:** ver tabela de bloqueios.
- **Próxima ação concreta:** no PC, `git pull` e rodar `uv run python -m jarvis.cli ops roteiro --raiz "C:\Users\adria\Desktop\Viana Enterprise\Videos Claude"`
  (só planeja; não baixa nem publica) e `ops hardware`.

## Bloqueios e autorizações
| Item | Situação | O que destrava |
|---|---|---|
| Hunter real | DEPENDENTE DE AUTORIZAÇÃO | chave gratuita da YouTube Data API no `.env` (`YOUTUBE_API_KEY`) |
| Codex | DEPENDENTE DE AUTORIZAÇÃO | instalar `@openai/codex` no PC após 24/12 (quarentena) e `codex login` com a conta ChatGPT |
| Hardware do PC (GPU/VRAM/CUDA) | não verificado | rodar `ops hardware` no PC |
| Blender | INDISPONÍVEL nesta nuvem; fluxo existente não usa Blender | opcional: `uv sync --group blender` |
| Relatórios de sábado | aguardando | conectar YouTube e TikTok |

## Inventário técnico (classificação)
| Componente | Classificação |
|---|---|
| Núcleo `jarvis/` (llm, memory, media, api, cost, security) | Funcional (testes de 16/12; mídia não re-testada hoje) |
| `jarvis/agents/graph.py` (LangGraph) | Funcional; sobreposto ao grafo determinístico da rodada (mantido para conversas abertas) |
| Pipelines por canal em `/mnt/project-files/<canal>/<data>/projeto` | Parcialmente funcional: copiados por data, sem módulo comum (reaproveitar o mais recente) |
| `roteiro/COMANDO_ROTEIRO.md` | Necessitando correção: quantidades legadas (corrigido por perfis; backup feito) |
| Longo do Undefined (19/12) | Necessitando correção: 7:42,8 em vez de 08:00 |
| Cortes do Undefined (17/12) | Desatualizado: abaixo de 70 s (anteriores à regra) |
| Monitor local de Brutos | Necessitando validação (desligado por padrão) |
| Pastas `_xfer*` em project-files | Redundante (cópias em partes para transferência; não apagadas) |
| `jarvis/ops/*`, subagentes, hook, painel | Implementado e testado |
| YouTube Data API, Codex | Implementado e não testado contra o serviço real |
