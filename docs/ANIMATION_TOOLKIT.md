# Kit de animação e vídeo

Este documento lista as 20 ferramentas pedidas em 16/12/2026: as 18 do post "18 ferramentas Open Source para criar animações", mais HyperFrames e find-skills. Para cada uma ele mostra como foi auditada, como está instalada e o resultado do teste real.

**Política aplicada:**
- Cada repositório foi clonado e lido antes da instalação.
- Procurei scripts que se instalam sozinhos, chamadas de rede, `eval`, uso de credenciais e instruções escondidas nos SKILL.md.
- Cada skill fica fixada num commit (`scripts/install_skills.sh`, arquivo `.jarvis-pin` em cada pasta).
- Nenhum script dos repositórios é executado na instalação.
- Pacotes npm e PyPI respeitam a quarentena de 7 dias.
- Telemetria desligada: `HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1` e `PYANNOTE_METRICS_ENABLED=false`.

| # | Ferramenta | Origem e licença | Forma de instalação | Teste real | Status |
|---|---|---|---|---|---|
| 01 | Reanimate | NiazMorshed2007/reanimate, MIT | skill `reanimate` | SKILL.md válido; os scripts usam bun e Playwright locais | PREPARADO (falta bun install na primeira execução) |
| 02 | Remotion Skills | remotion-dev/skills, MIT | 13 skills já instaladas antes | renders do Remotion | OPERACIONAL |
| 03 | Motion Design Skill | LottieFiles/motion-design-skill, MIT | skill `motion-design` | texto de referência, sem código | OPERACIONAL |
| 04 | Motionmaxxing | Tejashmakwana/motionmaxxing, Apache-2.0 | skill `motionmaxxing` | princípios usados no filme "Buraco negro"; os recursos de voz da ElevenLabs ficam desligados (pago) | OPERACIONAL (sem ElevenLabs) |
| 05 | Cinetic | Leonxlnx/cinetic, MIT | skills `cinetic` e `cinetic-studio` | kit Remotion de referência; a busca de imagens pagas exige chave e fica desligada | PREPARADO |
| 06 | MG Styles 15 | Vincentwei1021/mg-styles-15, MIT | skill de referência `mg-styles-15` (SKILL.md escrito por nós) | 15 estilos com prompt e código; os vídeos prontos não são baixados | OPERACIONAL (referência) |
| 07 | Huashu Art Motion | alchaincyf/huashu-art-motion, MIT | skill `huashu-art-motion` | SKILL.md válido (em chinês) | PREPARADO |
| 08 | Blender Skills | EL4CTEO/blender-skills, MIT | 28 skills `blender-*` e Blender 5.3.1 headless (`uv sync --group blender`, `bpy`) | render Cycles de uma esfera, 640x360, em 2,6 s | OPERACIONAL |
| 09 | FFmpeg | sistema | já existia | todo o pipeline de mídia | OPERACIONAL |
| 10 | Manim | ManimCommunity, MIT | já existia | `apps/science/orbits.py` | OPERACIONAL |
| 11 | Anidoodle | alexgreensh/anidoodle, Apache-2.0 | skill `anidoodle` | SKILL.md válido; os provedores de voz pagos (OpenAI, ElevenLabs) ficam desligados | PREPARADO |
| 12 | React Postprocessing | pmndrs/react-postprocessing, MIT | `@react-three/postprocessing` 3.2.2 e `postprocessing` 6.39.6 no studio | **no render do Remotion com WebGL por software o EffectComposer sai preto**; o filme faz bloom, vinheta, grão e tone mapping dentro do próprio shader | PARCIAL (funciona na web com GPU, não no render headless) |
| 13 | Three.quarks | Alchemist0823/three.quarks, MIT | `three.quarks` 0.18.0 no studio | instalado; ainda não usado em nenhuma composição | PREPARADO |
| 14 | Librosa | librosa, ISC | já existia | decodificação e curvas de energia | OPERACIONAL |
| 15 | WhisperX | m-bain/whisperX, BSD-2 | `uv tool install whisperx==3.8.6` com PyTorch CPU (`WITH_WHISPERX=1` no install.sh) | alinhou 75 palavras da narração do filme em 21 s; a diarização (pyannote) exige token do Hugging Face e não foi ativada | OPERACIONAL (sem diarização) |
| 16 | Openverse | api.openverse.org | host liberado na rede | a API respondeu, mas limitou a taxa de requisições anônimas (throttle de ~4 min) | PARCIAL |
| 17 | EffectCraft | storytold/effectcraft, MIT/Apache-2.0 | binário oficial 0.26.0, SHA-256 conferido | `effectcraft-cli render-frame` gerou um PNG em 13 ms | OPERACIONAL |
| 18 | Tweakpane | cocopon/tweakpane, MIT | `tweakpane` 4.0.5 no app web | instalado; painel de ajuste ainda não criado | PREPARADO |
| + | HyperFrames | heygen-com/hyperframes, Apache-2.0 | `hyperframes@0.10.25` (devDependency) e 7 skills | `init` + `render` geraram um MP4 1080x1920 de 10 s | OPERACIONAL |
| + | find-skills | vercel-labs/skills, MIT | skill `find-skills` e CLI `skills@1.10.1` | `skills find remotion` listou resultados (neste ambiente precisa de `NODE_USE_ENV_PROXY=1`) | OPERACIONAL |

## Achados da auditoria

- Nenhum instalador baixa e executa código remoto. O `install.sh` do motionmaxxing só cria um link simbólico e o `setup.sh` do reanimate só roda `bun install`.
- Os `eval(` encontrados são `page.eval` e `Runtime.evaluate` do Playwright e do CDP, usados para controlar o navegador local.
- Os hosts externos citados são bancos de imagens e sons (Pexels, Unsplash, NASA, Wikimedia, Openverse) e APIs pagas (ElevenLabs, OpenAI, Gemini). As APIs pagas só são usadas quando existe uma chave configurada, e nenhuma está.
- O HyperFrames pede, no SKILL.md, para enviar uma "nota de uso". Decidimos não enviar e desligamos a telemetria.
- O pyannote (dependência do WhisperX) tenta mandar métricas para otel.pyannote.ai. O host continua bloqueado e as métricas estão desligadas por variável de ambiente.

- O Trivy acha versões vulneráveis nos arquivos de dependências dos próprios kits: anidoodle (5 alertas), cinetic (4) e mg-styles-15 (30, Pillow 12.3.0). O JARVIS não instala essas dependências, então o scan delas é só informativo. Atualize as dependências antes de rodar o `npm install` ou `pip install` de um desses kits.
- O CLI `skills` trazia o `tar` 7, com 22 alertas. Forçamos `tar>=8.0.0` e testamos o `skills add` depois da troca.

## Como produzir um vídeo com qualidade

1. Roteiro e áudio: `apps/studio/films/buraco-negro/script.json` e depois `PYTHONPATH=. uv run python apps/studio/films/buraco-negro/build_audio.py`. Isso gera a narração Kokoro por linha, os tempos por palavra e a música e os efeitos sintetizados em código, mixados a -14 LUFS.
2. Imagem: crie uma composição Remotion como `src/films/buraco-negro/` (shader próprio e legendas cinéticas) ou use o HyperFrames (HTML com GSAP).
3. Render: `REMOTION_BROWSER=/usr/bin/google-chrome npx remotion render BuracoNegro out.mp4`. A concorrência fica fixada em 1 porque o WebGL por software corrompe quadros com várias abas.
4. Revisão: extraia quadros, olhe cada um e confira a narração com a transcrição antes de entregar.
