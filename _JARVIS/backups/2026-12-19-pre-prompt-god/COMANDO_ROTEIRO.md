# Comando ROTEIRO — o que fazer quando o Daniel disser "ROTEIRO"

Pasta base no PC: C:\Users\adria\Desktop\Viana Enterprise\Videos Claude
Canais: Canal Minecraft, Canal Roblox, Canal Undefined, Vídeos GTA. (Vídeos Serjão só se o Daniel pedir.)
Nunca postar nada. Orçamento R$ 0 (só ferramentas locais/gratuitas).

## Entregas de cada rodada
1. **Cortes de TODOS os vídeos nas pastas Brutos** de cada canal (9:16, mínimo 1min10, gancho → assunto → final com suspense).
   Mapear todos os cortes coerentes do bruto em PLANO_DE_CORTES.md; fazer 3 por rodada e guardar o resto para as próximas.
2. **Undefined: vídeo longo de ~8 min (16:9)** a partir do bruto, sem inserções (sem vinhetas/cartelas extras).
3. **Roblox:** 3 vídeos novos (mín. 1min10).
4. **Minecraft:** 1 vídeo por rodada (custo alto, 4–6 h), seguindo Canal Minecraft\REGRAS_DO_CANAL.txt, GUIA_DOS_ESTILOS.md e PLANO_DO_CANAL.md.
5. **GTA:** cortes narrados (voz jovem, humanizada, tom de gameplay), música de fundo baixa, guia SEO_GTA6_SHORTS.md.
6. Para CADA vídeo: **thumbnail + TXT** (título, descrição, hashtags, tags).
7. Salvar em <canal>\Finalizados\<data>\ (via /mnt/project-files + device_commit_files).

## Regras de edição (todos os canais)
Gancho no começo, assunto cativante no meio, final com suspense; edição limpa; sem som em transição de cena;
efeitos sonoros sempre abaixo da narração; legenda palavra por palavra; cortes bem feitos; sem tela de créditos.
Conferir quadros, áudio e duração antes de entregar.

## Equipe de agentes (subagentes, autorizados pelo Daniel)
Para cada canal, nesta ordem:
1. **DNA do Concorrente** — estuda canais que monetizam com views e retenção altas no nicho (formato, ritmo, duração, ganchos, thumbs). Saída: dna_<canal>.md.
2. **Mineração de palavras-chave (SEO)** — termos buscados no nicho, variações PT-BR/EN. Saída: seo_<canal>.md.
3. **Títulos** — pesquisa vídeos virais do nicho, analisa títulos e cria iguais ou melhores (40–60 caracteres, termo no início).
4. **Construtor de ganchos** — 3 opções de gancho para os 2 primeiros segundos de cada vídeo.
5. **Ghostwriter** — roteiro de narração completo pensado para retenção (gancho, loops abertos, final com suspense).
6. **Thumbnails** — 1 thumb por vídeo, coerente com a identidade.
7. **Identidade do canal** — paleta, fontes, estilo de legenda e thumb; mantém Marca\IDENTIDADE.md de cada canal.
Os editores (o pipeline de cada canal) montam o vídeo com o que esses agentes entregarem.
As análises ficam em /mnt/project-files/roteiro/<canal>/ e são reaproveitadas e atualizadas a cada rodada.

## Regra fixa do Daniel (19/12/2026): TODAS as skills e TODOS os agentes em toda criação de vídeo
Vale a partir da próxima leva (inclusive o agendamento de 20/12), para todos os canais:
- **Agentes:** um subagente separado por papel (DNA do Concorrente, SEO, Títulos, Ganchos, Ghostwriter, Thumbnails,
  Identidade), rodando de novo a cada leva e atualizando os arquivos em roteiro/<canal>/. Nada de reaproveitar sem atualizar.
- **Skills de edição:** ler e aplicar antes de montar: motionmaxxing (rodar look.py e lint.mjs), motion-design, hyperframes,
  docs/ANIMATION_TOOLKIT.md, jarvis-video-producer, jarvis-caption-designer, jarvis-motion-designer, jarvis-storyboard-creator,
  jarvis-scriptwriter, jarvis-smart-clipping (cortes), jarvis-video-editor, remotion-* (montagem em Remotion/HyperFrames
  com títulos e legendas animados), jarvis-3d-animator / jarvis-science-video-creator quando couber.
- **Análises de monetização e SEO (pedido do Daniel, 19/12):** antes de cada ROTEIRO, ler
  /mnt/project-files/roteiro/MONETIZACAO_2026-12-19.md (completo em https://claude.ai/artifact/2LcuW7maAg1K3z4cfiwTYF)
  e aplicar os melhores pontos em títulos, descrições, hashtags, ganchos, duração e formato:
  - Vídeos ORIGINAIS com mais de 1 min (TikTok Creator Rewards); nada de conteúdo de terceiros com pequenas mudanças.
  - Prioridade: 1 Novelinhas · 2 Roblox · 3 GTA 6 · 4 Undefined · 5 Minecraft. Cada canal com uma versão longa
    (filme completo da novelinha, compilação do Noob, longo de GTA).
  - Undefined: o longo do YouTube continua só com a máscara (decisão do Daniel em 19/12). Cortes curtos com 3–5 s de
    contexto narrado por nós, para não ser conteúdo reutilizado.
  - Evitar: trama repetitiva/feita por modelo, gameplay que não é nossa sem transformação, conteúdo infantil no YouTube,
    marcas no título.
  - Usar os temas em alta da análise (Natal/Ano-Novo; Roblox: Steal An Egg, Brookhaven, 99 Nights in the Forest,
    Murder Mystery 2, Steal a Brainrot; GTA 6: guias de dinheiro/carros, detalhes escondidos, "lugar insano";
    novelinhas de traição, herança e humilhação em família, em partes).
  - O agente de SEO e o de Títulos cruzam esses pontos com os arquivos de cada canal em roteiro/<canal>/.
- **Antes de entregar:** jarvis-video-quality-auditor, jarvis-content-compliance e jarvis-copyright-auditor em cada vídeo.

## Relatórios (quando o Daniel conectar YouTube e TikTok)
- **Agente de relatórios** — todo sábado, relatório de desempenho por canal e por vídeo.
- **Agente analista** — lê o relatório, define melhorias e atualiza os arquivos dos outros agentes (dna, seo, títulos, ganchos, roteiro, thumbs, identidade).
Ainda não agendado: depende do acesso às contas.
