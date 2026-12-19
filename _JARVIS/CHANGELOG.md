# Changelog

## 2026-12-19 — Prompt GOD v2.0 (camada operacional)
- Novo pacote `jarvis/ops/`: canais, estado de tarefas, protocolo, Hunter (+ YouTube Data API), recebimento de brutos,
  contrato do Roteiro e validação de entregas, biblioteca de prompts (Evaluator-Optimizer), loops, grafo, hardware/vagas,
  ponte Codex, catálogo de 43 papéis e roteador de comandos (`python -m jarvis.cli ops …`).
- 16 subagentes persistentes em `.claude/agents/` (inclui os 7 papéis do ROTEIRO).
- Hook que bloqueia downloads de vídeo; painel local `/ops/painel` (FastAPI).
- Perfis `config/channels/*.toml`; documentação `_JARVIS/*.md` e `AGENTS.md`.
- Backup da configuração anterior em `_JARVIS/backups/2026-12-19-pre-prompt-god/`.
