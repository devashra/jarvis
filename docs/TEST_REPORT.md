# TEST_REPORT — testes do ambiente

_Executados em 16/12/2026 neste ambiente de nuvem (Ubuntu 24.04, 4 vCPU, sem GPU)._
Material de teste: **sintético** gerado por `scripts/make_test_assets.py` (narração Kokoro + padrões do FFmpeg) e o vídeo de
amostra `vtest.avi` do repositório oficial do OpenCV (Apache-2.0). Nenhum material de terceiros com direitos autorais.

## Resumo
- Automatizados: **22 aprovados, 0 reprovados** (15 pytest, 3 Vitest, 4 Playwright) + typecheck/build/lint.
- Auditoria de segurança: **APROVADA** (1 risco aceito sem correção disponível).
- Testes obrigatórios (20): **20 aprovados**, alguns com ressalvas abaixo.

## Os 20 testes obrigatórios
| # | Teste | Resultado | Evidência |
|---|---|---|---|
| 1 | Aplicação web responsiva | APROVADO | `next build` ok; Playwright sem rolagem horizontal em desktop e iPhone 15 (emulado) |
| 2 | Interface futurista animada | APROVADO | Núcleo holográfico 3D (2.400 partículas, anéis), ondas sonoras, painéis; captura `demos/ui-desktop.png` |
| 3 | Vídeo vertical MP4 com Remotion | APROVADO | `science_short_9x16.mp4`: 1080×1920, H.264+AAC, 11 s, render em 45 s |
| 4 | Animação científica | APROVADO | Manim: Segunda Lei de Kepler (equação de Kepler resolvida numericamente), 720p30 |
| 5 | Animação 3D | APROVADO | `planet3d_9x16.mp4` (Three.js/R3F via @remotion/three, WebGL por software) |
| 6 | Legendas animadas | APROVADO | Palavra ativa destacada, sincronizada pelos tempos do Whisper; 9:16 e 16:9 |
| 7 | Transcrição de áudio | APROVADO (ressalva) | 33 palavras com tempos; texto correto exceto 1 palavra omitida ("a velocidades" → "velocidades") |
| 8 | Edição automatizada | APROVADO | 4 cenas detectadas exatamente; seleção automática de 2 cortes (5,2 s); reenquadramento 9:16 com 159/159 amostras com pessoa detectada |
| 9 | Processamento de áudio | APROVADO | Redução de ruído: SNR 4,7 → 10,8 dB; loudness −38,5 → −14,3 LUFS (alvo −14) |
| 10 | Narração | APROVADO | Kokoro pt-BR (pm_alex), 4,8 s de áudio gerados em 1,3 s |
| 11 | Agentes especializados | APROVADO | Offline (determinístico) e **IA real local** (Qwen3-1.7B via Ollama) |
| 12 | Delegação entre agentes | APROVADO | Supervisor → especialistas em paralelo → revisor; agente não relacionado não é acionado |
| 13 | Comunicação entre componentes | APROVADO | Interface → API (REST) → grafo → eventos SSE → interface; WebSocket ping/pong; teste e2e |
| 14 | Banco de dados local | APROVADO (ressalva) | SQLite (memória, checkpoints, custos). PostgreSQL+pgvector via Compose **não executado**: o download de imagens de contêiner é bloqueado pela rede deste ambiente |
| 15 | Persistência de memória | APROVADO | Memória e estado do grafo sobrevivem a "reinício" (novas instâncias leem o disco) |
| 16 | Servidores MCP autorizados | APROVADO | playwright, filesystem, git, jarvis-media: inicialização + ferramentas + chamada real; travessia `../` recusada |
| 17 | Testes automatizados de interface | APROVADO (ressalva) | Playwright Chromium desktop + iPhone emulado. Motor WebKit (Safari real) não testado: o navegador WebKit do Playwright não pôde ser baixado aqui |
| 18 | Auditoria de segurança | APROVADO | Ver SECURITY_AUDIT.md |
| 19 | Verificação de dependências | APROVADO | pip-audit, pnpm audit, Trivy; corrigidos mcp, wcmatch, semver |
| 20 | Controle de custos | APROVADO | 3 testes de bloqueio de orçamento |

## Falhas encontradas, causa e correção
| Falha | Causa | Correção |
|---|---|---|
| Transcrição quebrava (`metadata_errors`) | PyAV 19 mudou a API usada pelo faster-whisper 1.2.1 | Decodificação via librosa antes do Whisper |
| MediaPipe não carregava | Faltava `libEGL.so.1` | apt: libegl1, libgles2, libgl1 |
| Normalização parava em −21,6 LUFS | Limitador de pico ingênuo | Loudnorm EBU R128 em 2 passagens (FFmpeg) |
| Catálogo de provedores inválido | TOML não aceita `null` | Preço ausente = desconhecido |
| Artefato no disco do buraco negro | `clipPath` inválido em grupo rotacionado | Metade frontal desenhada sem rotação |
| Legenda cobria a cena em 16:9 | Fonte proporcional à largura | Tamanho pelo menor lado + posição por orientação |
| Remotion não baixava o navegador | `remotion.media` bloqueado | `REMOTION_BROWSER` aponta para o Chrome instalado |
| Playwright sem navegador | Versão esperada 1255, instalada 1243 | `PW_CHROMIUM` usa o Chromium existente |
| MCP filesystem 2.x falhava | Exige Node 24 | Versão 1.0.0 (linha atual compatível com Node 22) |
| MCP git "conexão fechada" no teste | Cliente de teste sem variáveis de proxy | Ambiente repassado ao processo |
| ESLint quebrava | typescript-eslint não suporta TS 7 | TypeScript 6.0.3 na interface |
| 3 CVEs no MCP SDK | Semgrep prendia `mcp<1.30` | Semgrep isolado; MCP 2.3 |
| Download do Whisper bloqueado | Hosts de CDN do Hugging Face | Liberados com sua aprovação |

## Pendências (não verificadas)
- Build da imagem Docker e stack Compose (bloqueio de registro de contêineres neste ambiente; `docker compose config` validado).
- Safari/WebKit real e instalação no Windows (`scripts/install.ps1` preparado, não executado).
- Plugins do Claude Code exercitados numa sessão interativa (estão instalados e habilitados).
- Integrações externas (APIs pagas, redes sociais, Google): não testadas — exigem autenticação.

## Reexecutar
```bash
bash scripts/run_all_tests.sh      # PW_CHROMIUM=<chromium> se o Playwright não baixar navegadores
bash scripts/security_scan.sh
```

## Kit de animação (17/12/2026, 00:10)
- pytest 16 aprovados (novo: transcrição de MP4); Vitest 3; Playwright 4 (com PW_CHROMIUM); tsc do studio ok.
- security_scan.sh: APROVADO (Ruff, mypy, Gitleaks, Semgrep 0, Trivy 0 no código do JARVIS, pnpm audit 0).
- Testes reais: Blender Cycles 2,6 s; EffectCraft render-frame 13 ms; HyperFrames MP4 1080x1920 10 s; WhisperX 75 palavras alinhadas; skills find/add ok; filme "Buraco negro" 31,8 s, -14,2 LUFS, quadros revisados.

## Kits de estilos de animação (17/12/2026)
- `scripts/install_animation_kits.sh` executado do zero: 16 s (commits fixados, `npm ci --ignore-scripts`, GSAP com SHA-256 conferido).
- Kit B (animation-styles, Remotion): **39/39** prévias renderizadas sem erro (18 s a 2 min 47 s cada).
- Kit A (claude-animation-skills, HyperFrames): **10/13** skills rápidas renderizadas (graph, dan-koe, minimalistic-graphics, kurzgesagt, breakdown, low-poly, map-route, minecraft, ps2, roblox, sims → 11 com o teste pt-BR); `vox` e `anthropic` passaram de 25 min em CPU e foram interrompidos.
- Motores: `zach-d-films` gera quadros com `GL=swiftshader` (5 s/quadro); `stick-figure` gera quadros; os vídeos completos precisam de `setup.sh --voice` (não instalado).
- Teste voxel pt-BR: 6 s, 1080x1920, 30 fps, H.264; quadros conferidos; render de 5 min 40 s.
- `security_scan.sh` não rodou por completo neste contêiner novo (gitleaks, semgrep e trivy não instalados); conferência manual de segredos no diff sem achados.
