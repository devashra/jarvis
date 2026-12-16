# SETUP_GUIDE — como instalar, usar e recuperar o ambiente

## Opção A — nuvem (recomendada, não ocupa seu PC)
Abra o projeto no Claude Code na web com o repositório `devashra/jarvis` e peça: "rode `bash scripts/install.sh`".
O disco da nuvem é temporário; o instalador recria tudo em poucos minutos.

## Opção B — outro servidor Linux / WSL2 no Windows
```bash
git clone https://github.com/devashra/jarvis && cd jarvis
bash scripts/install.sh                 # idempotente: pode rodar quantas vezes quiser
WITH_OLLAMA=1 bash scripts/install.sh   # opcional: IA local gratuita (~4,4 GB)
cp .env.example .env                    # tudo desativado por padrão
```

## Opção C — Windows nativo (não testado)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

## Uso diário
| Tarefa | Comando |
|---|---|
| API (agentes) | `uv run uvicorn jarvis.api.server:app --port 8000` |
| Interface | `pnpm web:dev` → http://localhost:3000 (no iPhone: publicar via HTTPS, ver CLOUD_OPTIONS.md) |
| Pedido aos agentes | `uv run python -m jarvis.cli run "Pesquise e roteirize um Short sobre Marte"` |
| Narração | `uv run python -m jarvis.cli tts "texto" apps/studio/public/narration.wav pf_dora` |
| Legendas | `uv run python -m jarvis.cli transcribe apps/studio/public/narration.wav apps/studio/public/captions.json` |
| Vídeo 9:16 | `cd apps/studio && npx remotion render ScienceShort out/short.mp4` |
| Vídeo 16:9 | `cd apps/studio && npx remotion render ScienceLandscape out/video.mp4` |
| Estúdio visual | `cd apps/studio && npx remotion studio` |
| Animação científica | `uv run manim -qh apps/science/orbits.py KeplerOrbits` |
| Cortes automáticos | `uv run python -m jarvis.cli autoedit longo.mp4 corte.mp4 30` |
| Vertical inteligente | `uv run python -m jarvis.cli vertical horizontal.mp4 vertical.mp4` |
| IA local | `OLLAMA_MODELS=models/ollama /opt/ollama/bin/ollama serve` e `JARVIS_ENABLED_PROVIDERS=ollama` |
| Testes / segurança | `bash scripts/run_all_tests.sh` / `bash scripts/security_scan.sh` |

Se o ambiente não conseguir baixar navegadores: `export REMOTION_BROWSER=/caminho/do/chrome` e `export PW_CHROMIUM=/caminho/do/chromium`.

## Ativar uma integração (quando você autorizar)
1. Crie a chave no site oficial do fornecedor (você mesmo; nunca envie senha no chat).
2. Coloque no `.env` e adicione o nome em `JARVIS_ENABLED_PROVIDERS`.
3. Se for paga: informe preços reais em `config/providers.toml` e defina `JARVIS_MONTHLY_BUDGET_BRL`.
4. Rode `uv run python -m jarvis.cli providers` para conferir.

## Pronto para o prompt mestre
O ambiente está pronto para receber o prompt mestre de desenvolvimento: abra o projeto no Claude Code (o `CLAUDE.md`,
os plugins e as Skills carregam automaticamente) e cole o prompt. O orquestrador é a skill `jarvis-orchestrator`.
