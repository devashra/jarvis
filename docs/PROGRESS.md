# PROGRESS — registro para retomar o trabalho

## 16/12/2026 — preparação inicial (concluída)
- Grupos validados em ordem: base (Python/Node) → Skills/Plugins oficiais → vídeo → multiagente → MCP → interface → segurança → Skills jarvis-* → instalador/CI → documentação.
- Estado: ver TEST_REPORT.md (20/20 testes obrigatórios aprovados, com ressalvas) e SECURITY_AUDIT.md (aprovado).

## Próximos passos sugeridos
1. Receber o prompt mestre do JARVIS.
2. Autenticação na API (antes de expor publicamente) e deploy da interface (Cloudflare Pages).
3. Testar Compose/PostgreSQL+pgvector num ambiente que permita baixar imagens de contêiner.
4. Importar a primeira exportação do TikTok Studio para `data/imports/tiktok/` e criar o painel real.
5. Decidir quais APIs de IA habilitar e com qual orçamento.

## 17/12/2026 — motor de estilos de animação e canal Minecraft
- Instalados e fixados: claude-animation-skills (`e225238`, 16 skills) e animation-styles (`7f7afbd`, 39 estilos). Script: `scripts/install_animation_kits.sh`.
- Roteador `jarvis-animation-styles` + guia `docs/ANIMATION_STYLES.md`. Pasta `VideoStudio/` (fora do Git).
- Testes: 39/39 estilos do kit B; 10/13 skills rápidas do kit A (vox e anthropic lentos demais em CPU); motores stick-figure e zach-d-films geram quadros, falta a voz (`setup.sh --voice`).
- Teste voxel pt-BR de 6 s entregue. **Vídeo do canal Minecraft (mínimo 1min10) aguarda o comando do Daniel** (plano e tempos em `docs/MINECRAFT_CHANNEL.md`).
- 17/12/2026 (noite): vídeo "A casa secreta" (parte 1) entregue no PC, em `Canal Minecraft\finalizados`, com capa e TXT. Código em `apps/voxel/casa-secreta/`.
- 17/12/2026 (noite): v2 da "Casa secreta" a pedido do Daniel: sem tela de créditos (termina no "PARTE 2?", 1min22) e efeitos/música com ducking forte (voz 15,5 dB ou mais acima em todas as falas). Salva como `minecraft_casa_secreta_parte1_v2.mp4` em `finalizados`. As duas regras valem para todos os vídeos (CLAUDE.md).
