# Decisões técnicas

| Data | Decisão | Motivo | Reversão |
|---|---|---|---|
| 16/12/2026 | Repositório privado `devashra/jarvis` + nuvem; PC só para render e brutos | economizar espaço no PC (Daniel) | — |
| 19/12/2026 | Prompt GOD v2.0 implementado **no repositório existente**, não numa segunda instalação no Desktop | o projeto já roda aqui; o prompt proíbe duplicar instalação | marco Git `pre-prompt-god` (0cd25a6) |
| 19/12/2026 | Quantidades da seção 03 viram perfis `config/channels/*.toml` (4+3+3+1 = 11) | a seção 03 prevalece sobre quantidades legadas; canal novo = arquivo novo | backup em `_JARVIS/backups/2026-12-19-pre-prompt-god/COMANDO_ROTEIRO.md` |
| 19/12/2026 | Novelinhas e Serjão preservados com `ativo = false` | o Prompt GOD define 4 canais ativos; nada foi apagado | trocar para `ativo = true` |
| 19/12/2026 | Roblox e Minecraft seguem no motor 3D existente (Three.js + HyperFrames), não Blender | o prompt manda usar o fluxo existente; o fluxo existente não é Blender | — |
| 19/12/2026 | Grafo determinístico próprio (`jarvis/ops/workflow.py`) para a rodada; LangGraph mantido para conversas abertas | grafo fixo e pequeno: LangGraph não traz ganho mensurável aqui | — |
| 19/12/2026 | Estado em SQLite + logs JSONL em `_JARVIS/` (fora do Git) | retomada após fechar app/reiniciar; sem servidor | — |
| 19/12/2026 | Hunter só com YouTube Data API oficial; sem chave = "Conexão indisponível" | proibido inventar título ou raspar páginas | — |
| 19/12/2026 | Codex via `codex exec --sandbox read-only` com login ChatGPT; login por chave de API recusado sem autorização | seção 11: sem API cobrada à parte | — |
| 19/12/2026 | Prompts de produção = `.claude/agents/*.md`; frontmatter e blocos `<!-- protegido -->` imutáveis pelo otimizador | agentes não mexem nas próprias permissões/limites | `ops reverter-prompt <agente>` |
| 19/12/2026 | Hook PreToolUse bloqueia yt-dlp e similares | zero downloads de brutos no Hunter/Roteiro | remover a entrada em `.claude/settings.json` |
