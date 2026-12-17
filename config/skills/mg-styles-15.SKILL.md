---
name: mg-styles-15
description: "Biblioteca de referência com 15 estilos de motion design (flat vector, line art, isométrico, 3D, cel, colagem, líquido, morph, bauhaus, synthwave, aurora glass, pixel, HUD e outros), cada um com prompt, notas de estilo e código-fonte completo. Use ao escolher ou copiar um estilo visual para um vídeo do JARVIS."
---

# MG Styles 15 (referência)

Fonte: github.com/Vincentwei1021/mg-styles-15 (MIT), commit fixado em `.jarvis-pin`.

Cada pasta em `demos/<nn-estilo>/` traz:
- `README.md`: notas do estilo e o prompt completo usado;
- `index.html`: o filme como página que desenha qualquer instante com `window.renderAt(t)`;
- `audio.py` e `cues.json`: trilha e efeitos sonoros sintetizados em código, com os tempos das batidas.

Como usar no JARVIS:
1. Leia o `README.md` do estilo desejado e adapte o prompt ao tema (ciência, produto etc.).
2. Reaproveite a paleta, a tipografia e as curvas de easing na composição Remotion ou HyperFrames.
3. Não copie logotipos nem marcas de terceiros que aparecem em algumas demos.

Os vídeos prontos (`videos/`) e as imagens do README não são instalados para economizar espaço.
