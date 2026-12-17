# DEPENDENCIES — inventário de dependências

Python: `pyproject.toml` + `uv.lock` (hashes fixados). Node: `package.json` + `pnpm-lock.yaml`.
**Quarentena contra ataques de cadeia de suprimentos:** uv `exclude-newer = 2026-12-09` e pnpm `minimumReleaseAge = 7 dias`
— versões publicadas há menos de 7 dias são ignoradas. Scripts de instalação npm bloqueados, exceto lista auditada (esbuild, sharp, compositor do Remotion).

## Decisão de arquitetura multiagente
| Avaliado | Decisão | Motivo |
|---|---|---|
| **LangGraph 1.3** | **ADOTADO** (orquestração) | Grafo de estados explícito, checkpoints (retomada após falha), paralelismo, human-in-the-loop, independente de fornecedor de LLM |
| LangChain (core) | Só `langchain-core` (dependência do LangGraph) | Evita camadas extras |
| CrewAI | Não adotado | Sobreposição com LangGraph; menos controle de estado |
| AutoGen | Não adotado | Projeto migrou para Microsoft Agent Framework; redundante |
| PydanticAI | Não adotado agora | Ótimo, mas redundante com LangGraph + Pydantic; candidato para agentes tipados no futuro |
| OpenAI Agents SDK | Não adotado | Acoplado ao ecossistema OpenAI |
| **LiteLLM** | **REJEITADO** | Pacote PyPI comprometido duas vezes em 2026 (março, v1.82.7/1.82.8; outubro, v1.107.0 e imagens Docker). Substituído por roteador próprio sobre SDKs oficiais |
| Anthropic, OpenAI, Google Gen AI SDKs | ADOTADOS (adaptadores) | SDKs oficiais; o adaptador OpenAI-compatível cobre DeepSeek, Groq, OpenRouter, Hugging Face e Ollama |
| Ollama | ADOTADO (IA local gratuita) | Executa modelos abertos sem custo |
| MCP SDK 2.3 | ADOTADO | Servidor MCP próprio + testes |
| Memória/RAG | sqlite-vec + FastEmbed (multilíngue) | Sem servidor, gratuito; migra para PostgreSQL + pgvector |
| Filas | Valkey (compose) preparado | Alternativa BSD ao Redis; fila em processo por enquanto |
| Observabilidade | structlog (logs JSON estruturados) | LangSmith desativado (serviço externo) |

## Python (versões instaladas)
| Grupo | Pacotes |
|---|---|
| núcleo | pydantic 2.14.4, pydantic-settings 2.16.4, fastapi 0.165.2, uvicorn 0.56.0, httpx 0.29.0, structlog 26.1.0, sqlalchemy 2.1.10, alembic 1.20.1, python-dotenv |
| ai | langgraph 1.3.0, langgraph-checkpoint-sqlite 3.1.3, langchain-core 1.9.2, anthropic 2.18.0, openai 3.66.0, google-genai 3.8.0, mcp 2.3.0, sqlite-vec 0.1.9, fastembed 0.9.1, huggingface-hub 1.33.0, tenacity |
| video | numpy 2.5.5, scipy 1.18.1, pillow 13.0.0, opencv-python-headless 5.1.0.95, scenedetect 0.7.4, librosa 1.0.1, soundfile 0.14.0, pyloudnorm 0.2.0, noisereduce 3.0.3, faster-whisper 1.2.1 (ctranslate2 4.9.2), mediapipe 1.3.0, manim 0.22.1 |
| voice | kokoro-onnx 0.6.1 (onnxruntime 1.32.0). VAD: Silero via faster-whisper (ONNX) |
| bi | pandas 3.1.2, polars 2.2.0, duckdb 2.0.1, plotly 7.2.0, openpyxl 3.1.5, reportlab 5.1.3, statsmodels 0.15.0 |
| quality | ruff 0.17.6, pytest 9.2.0, pytest-asyncio, mypy 2.4.1, bandit 1.9.4, pip-audit 2.10.1 |
| fora do venv | semgrep 1.189.0 (`uv tool`, isolado: prendia o MCP SDK numa versão vulnerável) |

Removido: `silero-vad` (puxava PyTorch com CUDA, +5 GB); o VAD Silero já vem em ONNX no faster-whisper.
Não instalado: `openai-whisper` (redundante com faster-whisper, exige PyTorch), `piper-tts` (GPL-3.0; Kokoro tem melhor qualidade pt-BR e é Apache-2.0), `openwakeword` (sem release desde 02/2024).

## Node — `apps/studio` (Remotion)
remotion e @remotion/* 4.0.549 (cli, captions, transitions, three, lottie, shapes, paths, media-utils, noise, motion-blur, zod-types),
react/react-dom 19.3.1, three 0.187.0, @react-three/fiber 9.8.2, @react-three/drei 10.7.9, gsap 3.15.1, lottie-web 5.13.0, zod 4.6.7, typescript 7.0.2.

## Node — `apps/web` (interface)
next 16.5.1, react 19.3.1, tailwindcss 4.3.5, motion 15.0.2, gsap 3.15.1, three 0.187.0, @react-three/fiber 9.8.2, @react-three/drei 10.7.9,
lucide-react 1.89.0, recharts 3.11.3, echarts 6.1.0, d3 7.9.2, clsx, tailwind-merge, class-variance-authority;
dev: typescript 6.0.3 (o typescript-eslint ainda não suporta TS 7), eslint 10 + eslint-config-next, prettier 3.10, vitest 5.1, @testing-library/react, jsdom, @playwright/test 1.65.2.
shadcn/ui: base pronta (Tailwind 4 + cva + tailwind-merge + lucide); componentes são adicionados sob demanda com `npx shadcn add`.
Override de segurança: `semver >= 7.8.6`.

## Modelos locais (fora do Git, SHA-256 no instalador)
| Modelo | Tamanho | Licença | Uso |
|---|---|---|---|
| Systran/faster-whisper-small | 464 MB | MIT | Transcrição |
| Kokoro v1.0 ONNX + vozes | 354 MB | Apache-2.0 | Narração pt-BR (pf_dora, pm_alex, pm_santa) |
| MediaPipe BlazeFace + EfficientDet-Lite0 | 5 MB | Apache-2.0 | Reenquadramento / rastreamento |
| paraphrase-multilingual-MiniLM-L12-v2 (FastEmbed) | ≈ 470 MB | Apache-2.0 | Memória semântica |
| Qwen3-1.7B Q8_0 GGUF (Ollama `jarvis-qwen3-1.7b`) | 1,8 GB | Apache-2.0 | IA local gratuita |

## Atualizar / desinstalar
```bash
# Python: ajuste exclude-newer (mantendo 7 dias de folga), depois
uv lock --upgrade && uv sync && bash scripts/run_all_tests.sh && bash scripts/security_scan.sh
# Node:
pnpm update -r && pnpm audit
# Remover tudo: apagar .venv/, node_modules/, models/, data/, /opt/ollama
```

## Kit de animação (16/12/2026)
- Node (studio): `@react-three/postprocessing` 3.2.2, `postprocessing` 6.39.6, `three.quarks` 0.18.0, `@remotion/google-fonts` 4.0.549. Web: `tweakpane` 4.0.5. Raiz: `hyperframes` 0.10.25 e `skills` 1.10.1 (devDependencies, versões de antes da quarentena).
- Python: grupo opcional `blender` com `bpy==5.3.1` (~430 MB). WhisperX 3.8.6 como `uv tool` isolado, com PyTorch CPU.
- Binário: EffectCraft 0.26.0 (`effectcraft-cli`), SHA-256 conferido contra o SHA256SUMS.txt oficial.
- Rede liberada com aprovação: api.openverse.org, skills.sh, download.pytorch.org e download-r2.pytorch.org.
- `pnpm-workspace.yaml` força `tar>=8.0.0` (o CLI `skills` trazia tar 7 com 22 alertas); `skills add` testado depois da troca.
