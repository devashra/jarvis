# Canal Minecraft (estética voxel)

Estado em 17/12/2026: **parte 1 entregue (v2)**: "A casa secreta", 1min22, sem créditos e com a narração sempre acima dos efeitos, 1080x1920, 30 fps, -14 LUFS. Código em `apps/voxel/casa-secreta/`.
O render final levou 12 min nesta nuvem (motor próprio em three.js a 0,8 s por quadro, 3 processos), bem menos que a estimativa feita com o HyperFrames.

## O que já funciona
- Skill base: `minecraft` do kit A (`docs/ANIMATION_STYLES.md`). Terreno em degraus com grama, flores e árvores; nuvens em blocos;
  casa que se monta bloco a bloco com quique; chaminé com poeira; janelas que acendem; fumaça; legenda em fonte pixelada (Pixelify Sans, OFL).
- Todas as texturas são desenhadas por código em 16x16. Não há arquivo, logo, personagem nem som oficial do Minecraft.
- Teste técnico em pt-BR: `VideoStudio/projetos/2026-12-17-teste-voxel/teste_voxel_ptbr.mp4`, 6 s, 1080x1920, 30 fps, H.264, sem som.
  Legendas "bloco por bloco" e "lar.". Render: 5 min 40 s nesta nuvem.

## Regra de duração (Daniel, 17/12/2026)
Todo vídeo para TikTok ou YouTube Shorts tem **no mínimo 1min10 (70 s)**. O pedido original falava em 30 s; vale a regra nova.

## Plano do vídeo de 70 s ou mais (quando o Daniel mandar)
Tema pedido: um jogador encontra um terreno vazio e constrói uma casa secreta bloco por bloco.

| Etapa | Como | Ferramenta |
|---|---|---|
| Roteiro e gancho (0 a 3 s) | narração em pt-BR de 70 s ou mais (cerca de 15 a 18 frases), com virada no meio para segurar a retenção | skill `jarvis-scriptwriter` |
| Cena | cópia do `template.html` da skill `minecraft`, ampliada: terreno procedural maior (morros, árvores, água), jogador em blocos original, casa secreta (porta escondida, sala subterrânea), 12 a 15 planos de câmera, partículas de quebra e colocação de blocos | three.js no HyperFrames |
| Legendas dinâmicas | palavra ativa em destaque, na área segura | tempos por palavra do WhisperX ou do Kokoro |
| Narração | Kokoro local (voz pt-BR), gratuita | `jarvis-voice-assistant` / `build_audio.py` como no filme "Buraco negro" |
| Efeitos sonoros | sintetizados em código (blocos, passos, vento, "pop"), trilha leve, mix a -14 LUFS | Python (numpy) + FFmpeg |
| Checagem | `--snap` em 8 a 10 instantes antes do render final; folha de contato com área segura | `anim.py sheet` |
| Auditoria | resolução, loudness, quadros pretos, legendas | `jarvis-video-quality-auditor` |

## Quanto tempo leva nesta nuvem (4 núcleos, sem GPU)
- A cena da skill custa cerca de **57 s de render por segundo de vídeo** (6 s em 5 min 40 s).
- Um vídeo de 70 s com a cena atual: **cerca de 1h10 por render final**. Com terreno maior, jogador e partículas: **de 1h30 a 2h30**.
- Dá para renderizar em trechos de ~10 s em paralelo e juntar com FFmpeg, mas com 4 núcleos o ganho é pequeno.
- Com 2 ou 3 rodadas de correção (quadros rápidos com `--snap` custam segundos), o trabalho todo leva **de 4 a 6 horas**.
- No PC do Daniel com placa de vídeo o render cai para poucos minutos (WebGL por hardware), mas o ambiente ainda não foi instalado lá.

## Regras do canal
- **Sem tela de créditos nem cartão final (Daniel, 17/12/2026).** O vídeo termina no gancho de suspense (ex.: "PARTE 2?"). Créditos e licenças vão só na descrição do post.
- **Efeitos, música e ambiente nunca por cima da narração (Daniel, 17/12/2026).** Durante a fala, os efeitos levam ducking de pelo menos 20 dB (ataque de 60 ms), a música e o ambiente também abaixam, e antes de entregar confira fala por fala que a voz fica pelo menos 15 dB acima do resto (`build_audio.py` imprime essa margem).
- Sem marca: não usar o nome "Minecraft" na tela, nem logo, texturas, mobs, sons ou fontes oficiais. No título, só como descrição ("estilo voxel / bloco por bloco"), e conferir a política da plataforma antes de publicar.
- Narração e trilha só com ferramentas locais gratuitas. Nada de ElevenLabs ou geração paga.
- Publicação só depois da aprovação do Daniel (skills `jarvis-content-compliance` e `jarvis-copyright-auditor`).
