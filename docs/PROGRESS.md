# PROGRESS — registro para retomar o trabalho

## 16/12/2026 — preparação inicial (concluída)
- Grupos validados em ordem: base (Python/Node) → Skills/Plugins oficiais → vídeo → multiagente → MCP → interface → segurança → Skills jarvis-* → instalador/CI → documentação.
- Estado: ver TEST_REPORT.md (20/20 testes obrigatórios aprovados, com ressalvas) e SECURITY_AUDIT.md (aprovado).

## Próximos passos sugeridos
1. Receber o prompt mestre do JARVIS.
2. Autenticação na API (antes de expor publicamente) e deploy da interface (Cloudflare Pages).
3. Testar Compose/PostgreSQL+pgvector num ambiente que permita baixar imagens de contêiner.
4. Importar a primeira exportação do TikTok Studio para `data/imports/tiktok/` e criar o painel real.
5. Decidir quais APIs de IA habilitar e com qual orçamento.

## 19/12/2026 — Prompt GOD v2.0 (camada operacional)
- Entregue: `jarvis/ops/` (canais, estado, Hunter, recebimento, Roteiro, validação, prompts, loops, grafo, hardware, Codex,
  comandos), 16 subagentes, hook anti-download, painel `/ops/painel`, documentação em `_JARVIS/`.
- Retomada e pendências: `_JARVIS/PROJECT_STATE.md`.

## 20/12/2026 — skills de vídeo curto
- Instaladas e fixadas 7 skills `viral-*` (vyralcontent/content-skills), sem a seção de anúncio do produto pago.
- Ligadas aos papéis do ROTEIRO: dna-concorrente, titulos, construtor-de-ganchos, ghostwriter e seo-palavras-chave (passo 0 de cada agente + `ROLE_SKILLS`).
- `last30days-skill` reprovada na auditoria (cookies do navegador, contas, yt-dlp).
