# Viana Enterprise — contexto essencial

Empresa digital do Daniel: criação, produção, distribuição e monetização de vídeos. JARVIS = Claude como
diretor executivo e coordenador; OpenAI/Codex como especialista complementar (quando autenticado).
Idioma: português do Brasil. Orçamento padrão: R$ 0. O Daniel publica manualmente; o JARVIS nunca posta.

## Perfil ativo de produção (Prompt GOD v2.0, seção 03) — fonte: `config/channels/*.toml`
| Canal | Pasta no PC (Videos Claude\…) | Fluxo | Por rodada |
|---|---|---|---|
| Undefined (fileundefined) | Canal Undefined | bruto do Daniel → 3 cortes 9:16 + 1 longo 16:9 de 08:00 | 4 |
| GTA | Vídeos GTA | bruto do Daniel → 3 cortes 9:16 (longo só sob pedido) | 3 |
| Roblox ("Histórias do Noob") | Canal Roblox | original 3D (Three.js + HyperFrames) | 3 |
| Minecraft (voxel) | Canal Minecraft | original 3D (Three.js + HyperFrames) | 1 |
Lote completo com insumos: **11 vídeos únicos**. Novelinhas e Serjão ficam preservados, fora do perfil ativo.

## Regras de todos os vídeos (instruções do projeto)
9:16 com no mínimo 1min10 · gancho → meio cativante → final com suspense · edição limpa, sem som nas transições ·
legenda palavra por palavra · efeitos e música nunca cobrem a narração · sem tela de créditos ·
sempre thumbnail + TXT (título, descrição, hashtags/tags) · 7 papéis do ROTEIRO como subagentes separados.
Undefined: longo só com a máscara do vídeo de 57 mil views, com legenda, sem inserções; inserções em movimento só nos cortes.
GTA: cortes sem pular de cena, música livre de direitos, narração de gameplay com voz jovem e humanizada.

## Ambiente real (verificado em 19/12/2026)
- Código: repositório privado `devashra/jarvis` (este). Execução de IA: Claude Code na nuvem + PC do Daniel (Windows).
- PC: `C:\Users\adria\Desktop\Viana Enterprise\Videos Claude` (pasta aprovada). Renderizações pesadas rodam no PC.
- Nuvem: 4 núcleos, 16,9 GB RAM, sem GPU, sem Blender/Codex/Ollama instalados.
- O fluxo 3D existente de Roblox e Minecraft é Three.js + HyperFrames, **não Blender**. Blender (bpy 5.3.1) é opcional (`uv sync --group blender`).
