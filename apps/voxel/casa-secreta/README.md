# A casa secreta (canal Minecraft, parte 1)

Animação voxel 3D original em three.js, 1080x1920, 30 fps, 1min26 (regra do canal: no mínimo 1min10).
Gancho (0 a 1 s, flash do final) → construção bloco a bloco → sala secreta → noite → o estranho em cima da entrada → "PARTE 2?" → créditos.

| Arquivo | O que faz |
|---|---|
| `roteiro.json` | as 17 falas |
| `tools/tts.py` | narração Kokoro local (voz `pm_alex`), uma faixa por fala |
| `tools/timeline.py` | tempos das falas e das palavras (faster-whisper `small`) → `timeline.json` |
| `web/world.js` | terreno, casa, escavação, sala, caminhos dos personagens e linha do tempo |
| `web/scene.js` | cena three.js, câmeras, partículas, legendas, créditos e capa (`window.thumb`) |
| `web/textures.js` | texturas 16x16 procedurais (adaptadas de claude-animation-skills, MIT) |
| `build_audio.py` | trilha, efeitos e mixagem sintetizados em numpy |
| `tools/render.mjs`, `tools/render_all.sh` | render quadro a quadro no Chromium (3 partes em paralelo) |

Antes de renderizar copie `three.module.js` (kit `node_modules/three/build`) para `web/vendor/` e as fontes Pixelify Sans e Inter para `web/fonts/`.
O render desta nuvem levou cerca de 12 min (0,8 s por quadro por processo, 3 processos), com escala interna de 0,75.
