# ENVIRONMENT — ambiente de desenvolvimento do JARVIS

_Última verificação: 16/12/2026._

## Onde o ambiente roda
| Item | Valor |
|---|---|
| Local | Servidor na nuvem (Claude Code na web), independente do PC e do iPhone do Daniel |
| Sistema | Ubuntu 24.04.5 LTS, x86_64, kernel 6.18 |
| CPU / RAM / GPU | 4 núcleos / 15 GB / **sem GPU** (tudo validado em CPU) |
| Disco | 252 GB (61 GB livres no início) |
| Persistência | Código no GitHub privado `devashra/jarvis`; cópia em `jarvis/` nos arquivos do projeto. O disco do servidor é apagado em até 30 dias: o instalador recria tudo. |
| Rede | Restrita por lista de permissões. Liberados nesta sessão (com aprovação do Daniel): Hugging Face (`huggingface.co`, `cdn-lfs*.hf.co`, `*.xethub.hf.co`, `us/eu.aws.cdn.hf.co`). Bloqueados: Docker Hub com limite, `semgrep.dev`, `ollama.com`, `remotion.media`, CDN do Playwright. |

## Ferramentas base (pré-existentes ou instaladas)
| Ferramenta | Versão | Origem |
|---|---|---|
| Python | 3.13.18 (sistema) + 3.12.13 (uv, reserva) | Ubuntu / uv |
| uv | 0.11.32 | pré-instalado |
| Node.js / npm / pnpm | 22.23.5 / 10.9.9 / 10.28.0 | pré-instalado |
| Git | 2.43.0 | pré-instalado |
| FFmpeg / FFprobe | 6.1.1 | pré-instalado |
| Chrome for Testing / Chromium | 158 / build 1243 | pré-instalado (usado pelo Remotion e Playwright) |
| Docker / Compose | 29.9.3 | pré-instalado (daemon iniciado manualmente) |
| Claude Code CLI | 2.1.350 | pré-instalado |
| Ollama | 0.40.22 | GitHub Releases oficial → `/opt/ollama` |
| Gitleaks | 8.30.1 | GitHub Releases, SHA-256 verificado |
| Trivy | 0.77.0 | GitHub Releases, SHA-256 verificado |
| Semgrep | 1.189.0 | PyPI, isolado com `uv tool` |
| libcairo2-dev, libpango1.0-dev, libegl1, libgles2, zstd | Ubuntu 24.04 | apt (para Manim e MediaPipe) |

## Estrutura
```
jarvis/            núcleo Python (agentes, roteador, memória, mídia, API, MCP, segurança)
apps/studio/       Remotion (vídeos por código)
apps/science/      Manim (animações científicas)
apps/web/          interface Next.js
config/            provedores de IA e MCPs desativados
.claude/           settings (plugins), skills oficiais e personalizadas
.mcp.json          servidores MCP do projeto
scripts/           instaladores, testes, auditoria, gerador de skills
tests/             testes Python
docs/              esta documentação
models/ data/ output/   (fora do Git; recriados pelo instalador)
```

## Requisitos computacionais
| Uso | Mínimo | Recomendado |
|---|---|---|
| Núcleo + agentes offline | 2 vCPU, 4 GB RAM | 4 vCPU, 8 GB |
| Transcrição (Whisper small, CPU int8) | 4 GB RAM | 8 GB |
| Renderização Remotion 1080p | 4 vCPU, 8 GB | 8 vCPU, 16 GB (≈45 s por 11 s de vídeo em 4 vCPU) |
| IA local (Qwen3 1.7B) | 4 GB RAM | 8 GB; modelos maiores pedem GPU |
| Disco total instalado | ≈ 9 GB (venv 2,4 GB, node_modules 1,2 GB, modelos 2,8 GB, Ollama 2,6 GB) | 20 GB livres |
