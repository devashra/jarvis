# MCP_SERVERS — servidores MCP

Ativos em `.mcp.json` (escopo do projeto, versões fixadas). Todos testados com o cliente oficial MCP (stdio):
inicialização, listagem de ferramentas e uma chamada real.

| Servidor | Versão | Origem / Licença | Ferramentas | Acesso | Status |
|---|---|---|---|---|---|
| playwright | @playwright/mcp 0.0.86 | Microsoft / Apache-2.0 | 25 (navegação, cliques, capturas) | Navegador isolado e headless; acessa a web | OPERACIONAL |
| filesystem | @modelcontextprotocol/server-filesystem 1.0.0 | MCP oficial / MIT | 14 | **Restrito** a `apps/`, `assets/`, `output/`, `docs/` | OPERACIONAL |
| git | mcp-server-git 2026.12.5 | MCP oficial / MIT | 14 | Só este repositório | OPERACIONAL |
| jarvis-media | próprio (jarvis/mcp_servers) | este projeto | probe_media, detect_scenes, measure_loudness, transcribe_audio | Só a pasta do projeto; recusa `../` (testado) | OPERACIONAL |
| context7 | remoto (plugin) | Upstash | docs de bibliotecas | Internet | INSTALADO, AGUARDANDO CONFIGURAÇÃO |

Notas: filesystem 2.x exige Node 24 (o ambiente usa Node 22 LTS); a linha 1.0.0 é a atual compatível.
O MCP SDK Python foi atualizado para 2.3.0 (a 1.29 tinha 3 CVEs) e o servidor próprio migrado para `MCPServer`.

## Preparados e DESATIVADOS (exigem login) — `config/mcp.disabled.json`
| Servidor | Oficial? | Requer | Status |
|---|---|---|---|
| GitHub MCP (`api.githubcopilot.com/mcp`) | sim (GitHub) | Token pessoal (PAT) | AGUARDANDO AUTENTICAÇÃO |
| Supabase MCP (`mcp.supabase.com`, somente leitura) | sim | Conta Supabase + OAuth | AGUARDANDO AUTENTICAÇÃO |
| Vercel MCP (`mcp.vercel.com`) | sim | Conta Vercel + OAuth | AGUARDANDO AUTENTICAÇÃO |
| Cloudflare (docs e bindings) | sim | Conta Cloudflare (docs não exige) | AGUARDANDO AUTENTICAÇÃO |

## Categorias pesquisadas sem servidor instalado
| Categoria | Situação |
|---|---|
| Docker MCP | Docker MCP Toolkit exige Docker Desktop; não instalado (o ambiente não tem Docker Desktop). |
| PostgreSQL / SQLite MCP | Servidores de referência foram arquivados pelo projeto MCP. A memória do JARVIS usa SQLite direto; para Postgres, usar Supabase MCP (oficial) quando autorizado. |
| Google Drive/Docs/Sheets/Calendar/Gmail/Contacts | Disponíveis como **conectores do Claude** (oficiais, com OAuth). Não instalados como MCP local para não manipular credenciais Google. AGUARDANDO AUTENTICAÇÃO. |
| Blender MCP (ahujasid/blender-mcp) | Terceiro; executa Python arbitrário dentro do Blender e o Blender não está instalado. INDISPONÍVEL até auditoria + instalação do Blender. |
| FFmpeg MCP de terceiros | Substituído pelo `jarvis-media` próprio (auditável). |
| Remotion MCP | O MCP oficial do Remotion serve para **licenças/compras**; não instalado (orçamento R$ 0). Renderização é feita via CLI. |
| Narração/áudio, imagens, vídeo (ElevenLabs, Leonardo, Kling) | APIs pagas; adaptadores preparados, desativados. PENDENTE DE INVESTIMENTO. |
| YouTube, Instagram, TikTok, Meta Business | Sem MCP oficial confiável. Usar APIs oficiais (ver INTEGRATIONS.md). AGUARDANDO APROVAÇÃO. |
| Pesquisa na internet | Ferramentas nativas do Claude (WebSearch/WebFetch) + context7. |
| Google Trends, CRM, e-commerce | Sem API/MCP oficial gratuita confiável; operação assistida (importação de relatórios). |

## Testar novamente
```bash
uv run pytest -q tests/test_mcp.py            # MCP próprio via protocolo real
```
