# Ferramentas e as nove integrações (verificado em 19/12/2026)

Legenda: IMPLEMENTADO E TESTADO · IMPLEMENTADO E NÃO TESTADO · PARCIALMENTE IMPLEMENTADO · DEPENDENTE DE AUTORIZAÇÃO · INDISPONÍVEL · BLOQUEADO

| # | Integração | Situação | Versão / licença / custo | Teste executado | Alternativa local |
|---|---|---|---|---|---|
| 1 | YouTube Data API v3 | DEPENDENTE DE AUTORIZAÇÃO (falta `YOUTUBE_API_KEY` no .env) | oficial, cota grátis 10.000 un./dia | adaptador testado com transporte simulado (cota, cache, lotes de 50, métricas ocultas ≠ 0) | sem chave, o Hunter responde "Conexão indisponível: YouTube Data API" |
| 2 | APIs de bancos de mídia | PARCIALMENTE IMPLEMENTADO (Openverse, NASA e Wikimedia liberados na rede; sem adaptador novo) | grátis; licença por item | — | gravuras de domínio público já usadas |
| 3 | yt-dlp | BLOQUEADO por padrão (hook) | não instalado | hook testado (bloqueia yt-dlp/yt_dlp/youtube-dl) | — |
| 4 | Faster Whisper | IMPLEMENTADO (jarvis/media/transcribe.py) | MIT, local | testes do ambiente de 16/12 | whisper.cpp |
| 5 | PySceneDetect | IMPLEMENTADO (jarvis/media/scenes.py) | BSD-3, local | testes de 16/12 | ffmpeg scdet |
| 6 | OpenCV | IMPLEMENTADO (jarvis/media/reframe.py) | Apache-2.0, local | testes de 16/12 | — |
| 7 | FFmpeg / ffprobe | IMPLEMENTADO E TESTADO (validação nova) | 6.1.1, LGPL/GPL | 50 testes novos + validação de entregas reais | — |
| 8 | HyperFrames | IMPLEMENTADO (skills hyperframes*, motores 3D de Roblox/Minecraft) | local, sem créditos hospedados | renders de 17–19/12 | Remotion |
| 9 | Claude + Codex | Claude: em uso. Codex: INDISPONÍVEL nesta nuvem; DEPENDENTE DE AUTORIZAÇÃO no PC (`codex login` com a conta ChatGPT) | @openai/codex 0.179.0, Apache-2.0 (publicado 17/12: respeita a quarentena de 7 dias até 24/12) | ponte testada com duplo de teste (argumentos, somente leitura, schema, recusa de recursão e de login por chave de API). **Nenhuma resposta real do Codex ainda.** | fluxo local continua sem Codex |

## Candidatos avaliados (não instalados sem necessidade)
Ollama (MIT; precisa de GPU para valer a pena — PC a verificar), ComfyUI (GPL-3.0; GPU), Z-Image e Wan2.2 (Apache-2.0; GPU 8–24 GB+),
Qwen3-TTS (Apache-2.0; alternativa ao Kokoro), auto-editor (Unlicense), n8n (Sustainable Use License: não é OSI; uso interno ok),
playwright-mcp (Apache-2.0), servers MCP oficiais (MIT). Decisão: nenhum entra antes do inventário de hardware do PC.
Downloads acima de 5 GB exigem autorização (`jarvis/ops/hardware.py: can_download`).

## 20/12/2026 — carrossel "100 coisas para instalar no Claude"
- IMPLEMENTADO: 7 skills `viral-*` (vyralcontent/content-skills @ 349e495, MIT), usadas por dna-concorrente, titulos, construtor-de-ganchos, ghostwriter e seo-palavras-chave.
- REPROVADO: last30days-skill (cookies do navegador, contas, yt-dlp). Avaliação das 60 ferramentas em `/mnt/project-files/pesquisas/carrossel_100_coisas_claude_2026-12-20.md`.
