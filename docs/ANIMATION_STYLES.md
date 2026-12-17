# Estilos de animação por código (55 estilos)

Instalados em 17/12/2026 a partir de dois repositórios, ambos MIT, auditados e fixados num commit.
Nada usa IA de imagem, vídeo ou voz paga: cada quadro é desenhado por código (three.js, GSAP, SVG, canvas).

| Kit | Repositório | Commit | O que traz | Motor |
|---|---|---|---|---|
| A | artemnovitckii/claude-animation-skills | `e225238` | 16 skills de Reels 9:16 (minecraft, low-poly, roblox, ps2...) | HyperFrames 0.8.34 + three.js 0.169 + GSAP 3.12.5; Playwright 1.49 nos motores |
| B | deenukhan/animation-styles | `7f7afbd` | 39 estilos que recontam a mesma história de 5 s (4:5) | Remotion 4.0.534 |

## Instalação e uso

```bash
bash scripts/install_animation_kits.sh   # idempotente: clona nos commits fixados e instala só as dependências
source scripts/anim_env.sh               # telemetria desligada, navegador compatível, WebGL por software
```

- Os kits ficam em `.cache/vendor/` (fora do Git). **Eles não são ligados em `.claude/skills`**, para não colocar 55 estilos no contexto de uma vez.
  A skill `jarvis-animation-styles` faz o papel de roteador: escolhe um estilo e lê só o `SKILL.md` dele.
- Projetos ficam em `VideoStudio/` (`projetos/`, `roteiros/`, `animacoes/`, `audios/`, `finalizados/`), também fora do Git.

### Diferenças em relação à instalação oficial (e por quê)

| Passo oficial | O que fizemos | Motivo |
|---|---|---|
| `./install.sh` cria links em `~/.claude/skills` | não rodamos | o Daniel pediu para não usar `~/.claude/skills`; o roteador evita carregar tudo |
| `kit/setup.sh` baixa o GSAP do cdnjs | GSAP 3.12.5 do pacote npm oficial, SHA-256 conferido no script | cdnjs bloqueado na rede desta nuvem |
| `kit/setup.sh` baixa o Chromium 1148 do Playwright | `.cache/pw-compat` com links para o Chromium já instalado (`/opt/pw-browsers`) | CDN do Playwright bloqueado; no PC do Daniel o download normal funciona |
| `npm install` | `npm ci --ignore-scripts` | nenhum script de instalação de terceiros roda |
| Remotion baixa o headless shell de remotion.media | `REMOTION_BROWSER_EXECUTABLE=/usr/bin/google-chrome` (patch de 2 linhas em `remotion.config.ts`) | host bloqueado; o headless shell não confia no certificado do proxy e as fontes do Google falham |
| motores three.js com GPU | `GL=swiftshader` | a nuvem não tem GPU; sem isso o `zach-d-films` trava esperando o WebGL |
| `setup.sh --voice` (Kokoro + Parakeet, ~1 GB) | **não instalado ainda** | o Daniel pediu sem voz por enquanto; o JARVIS já tem Kokoro e WhisperX para narração |

## Auditoria (resumo)

- Licenças MIT nos dois repositórios. Nenhum `postinstall`, `eval` ou download escondido. Os `spawn` só chamam `ffmpeg` e o próprio Remotion.
- Hosts citados no código: cdnjs (GSAP), files.pythonhosted.org (teste de IPv6 do setup), github.com (modelos de voz), api.elevenlabs.io (pago, só com `ELEVENLABS_API_KEY`, que não existe aqui).
- O servidor local do `zach-d-films` escuta só em 127.0.0.1 e não serve arquivos fora da pasta do motor.
- Pacotes npm todos com mais de 7 dias (quarentena): remotion 4.0.534 (07/10/2026), hyperframes 0.8.34 (10/09/2026), playwright 1.49.1, three 0.169.0, gsap 3.12.5.
- O HyperFrames baixa o próprio chrome-headless-shell no primeiro render (storage.googleapis.com). Telemetria desligada com `HYPERFRAMES_NO_TELEMETRY=1` e `DO_NOT_TRACK=1`.
- Os nomes das skills descrevem uma estética (Minecraft, Roblox, PS2, The Sims, Kurzgesagt, Lego). Os kits não trazem arquivos, logos nem texturas oficiais. **Nunca use esses nomes na tela nem venda o vídeo como conteúdo oficial.**

## Kit A: 16 skills (Reels 1080x1920, 30 fps, sem som)

Cada skill rápida é `spec.json → template.html → HyperFrames → MP4 + folha de contato` (a moldura vermelha é a área segura do Instagram).
Para usar: leia `$ANIM_CAS/skills/<nome>/SKILL.md`, escreva o spec e rode `python3 "$ANIM_CAS/skills/<nome>/build.py" spec.json` (`--snap 1.5,3` para quadros rápidos).
Para mudar a cena, copie o `template.html` para o projeto e aponte `"template": "minha-cena.html"` no spec.

| Skill | Visual | Duração padrão | Teste nesta nuvem (4 núcleos, sem GPU) |
|---|---|---|---|
| `minecraft` | casa voxel se monta bloco a bloco num morro gramado, chaminé, janelas acendem, fumaça | 4 s | OK: 4 s em 4 min 31 s; teste pt-BR de 6 s em 5 min 40 s, sozinho |
| `low-poly` | 3D estilo PS1/N64, pixels grandes, vértices tremendo | 4,8 s | OK, 2 min 17 s |
| `roblox` | mundo de blocos com bonecos de plástico, legenda de uma palavra | 4,4 s | OK, 11 min 42 s |
| `ps2` | cena de jogo de mundo aberto de 2001 a 2005 numa TV antiga | 4,4 s | OK, 4 min 54 s |
| `sims` | casa sem paredes vista de cima, cristal flutuante, barras de necessidade | 4,4 s | OK, 4 min 59 s |
| `vox` | colagem de papel sobre mapa dobrado, linha vermelha, marca-texto | 4,4 s | **não terminou em 25 min** (sozinho na máquina); usar só com GPU ou reduzir a cena |
| `anthropic` | horizonte fixo e mundos que se alternam, tom de filme de lançamento | 4,4 s | **não terminou em 25 min** (com outros renders em paralelo); reteste sozinho em andamento |
| `breakdown` | celular explodido em camadas, cada peça com rótulo | 4,2 s | OK, 2 min 18 s |
| `map-route` | mapa 3D de cidade com rota que se desenha e pino | 4 s | OK, 2 min 27 s |
| `kurzgesagt` | espaço em vetor chapado, planetas com brilho e etiquetas | 4 s | OK, 14 s |
| `graph` | uma linha e um número grande que sobe | 4 s | OK, 16 s |
| `dan-koe` | arte de linha branca no preto: um ponto vira árvore | ~5 s | OK, 12 s |
| `minimalistic-graphics` | degraus finos e um ponto branco que sobe | ~5 s | OK, 13 s |
| `stick-figure` | explicador com bonecos palito, música, efeitos e narração (30 a 45 s) | roteiro | quadro de teste OK; o vídeo completo precisa de `setup.sh --voice` |
| `zach-d-films` / `zach-3d-films` | explicador 3D "e se...?" com bonecos de desenho, sincronizado com a voz | roteiro | quadro de teste OK em 5 s/quadro com `GL=swiftshader`; precisa de voz |

## Kit B: 39 estilos (Remotion, 1080x1350 4:5, 150 quadros)

Todos contam a mesma história (chaleira serve chai num copo de barro) para servir de molde. Para recontar com outra história:
`$ANIM_AST/SKILL.md`, seções 3 a 5 (seis tempos da história, arquivo de formas, `src/films/<ideia>-<estilo>.tsx`).
Para 9:16 é preciso mudar o tamanho da composição no `Root.tsx` do projeto novo e reposicionar a cena.

```bash
cd "$ANIM_AST"
npm run render -- 64            # prévia 720x900 em out/
npm run render -- 64 --frames   # 6 quadros de checagem
npm run render -- 64 --final    # 2160x2700
```

**Teste:** os 39 estilos renderizaram a prévia sem erro (de 18 s a 2 min 47 s cada; os 3D 57, 58, 59 e 62 são os mais lentos).

| Família | Estilos (número e nome) |
|---|---|
| Lousa | 01 whiteboard · 02 chalkboard · 05 notepad-doodle · 06 blueprint |
| Desenho e pintura | 08 hand-drawn · 09 urban-sketch · 10 crayon-book · 11 watercolour · 13 one-line · 16 cel-line-boil |
| Desenho animado | 17 flat-vector · 21 cel-anime-80s · 22 stick-figure |
| Papel e bonecos | 23 cut-out · 24 red-papercut · 25 paper-pop-up · 27 shadow-puppet |
| Gravura | 28 woodcut · 29 engraving · 31 silkscreen-poster · 33 ukiyo-e · 34 art-deco · 35 stained-glass |
| Gráfico | 39 memphis-diorama · 51 sticker-explainer · 52 math-diagram |
| Visual 3D | 57 low-poly-island · 58 brick-toy · 59 glass-product · 62 claymation · 80 lidar-survey |
| Cinema antigo | 70 silent-film · 71 newsreel |
| Telas e ciência | 64 pixel-art-rpg · 81 microscope · 84 hologram-hud · 85 circuit-board |
| Abstrato | 87 liquid-motion · 89 generative-abstract |

## Qual estilo usar

| Pedido | Estilo |
|---|---|
| Minecraft, voxel, "bloco por bloco" | A `minecraft` (base para o canal Minecraft) |
| jogo antigo, PS1, N64 | A `low-poly` |
| jogo de 2003, GTA antigo | A `ps2` |
| bonecos de blocos, obby | A `roblox` |
| ciência, espaço | A `kurzgesagt`, B 81 microscope, B 84 hologram-hud |
| curiosidade "e se...?" com narração | A `zach-d-films` |
| explicador simples com narração | A `stick-figure` |
| número, crescimento, resultado | A `graph` |
| frase motivacional | A `dan-koe`, A `minimalistic-graphics` |
| rota, viagem | A `map-route` |
| produto desmontado | A `breakdown` |
| 8-bit, retrô | B 64 pixel-art-rpg |
| peças de montar | B 58 brick-toy (nunca chamar de Lego) |
| filme antigo | B 70 silent-film, B 71 newsreel |

## Tempos

Medidos nesta nuvem (4 núcleos, sem GPU, WebGL por software):
- 2D (GSAP/SVG): cerca de 3 s de render por segundo de vídeo.
- 3D (three.js, sombras): de 30 s a 70 s de render por segundo de vídeo.
- **Vídeo Minecraft de 70 s (mínimo para TikTok e Shorts) em 1080x1920:** ver `docs/MINECRAFT_CHANNEL.md`.
