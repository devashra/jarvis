# INTEGRATIONS — integrações externas

Regra: **toda integração que exige login, chave ou aprovação está DESATIVADA** até o Daniel autorizar.
Assinaturas de chat (ChatGPT Plus, Claude Pro/Max, Gemini Advanced) **não incluem** acesso gratuito às APIs.

## Inteligências artificiais (adaptadores em `jarvis/llm/providers.py`, catálogo em `config/providers.toml`)
| Fornecedor | Adaptador | Requer | Custo | Status |
|---|---|---|---|---|
| Offline (motor determinístico, não é IA) | OfflineProvider | nada | R$ 0 | OPERACIONAL (testes e último recurso) |
| Ollama (modelos locais) | OpenAI-compatível | servidor Ollama | R$ 0 | **OPERACIONAL** — testado com Qwen3-1.7B: delegação real entre 2 agentes, ~55 s em CPU |
| Claude (API Anthropic) | AnthropicProvider (SDK oficial) | `ANTHROPIC_API_KEY` | pago por token | AGUARDANDO AUTENTICAÇÃO |
| OpenAI GPT / Codex (API) | OpenAI-compatível | `OPENAI_API_KEY` | pago | AGUARDANDO AUTENTICAÇÃO |
| Gemini | GeminiProvider (google-genai) | `GEMINI_API_KEY` | camada gratuita com limites | AGUARDANDO AUTENTICAÇÃO |
| DeepSeek | OpenAI-compatível | `DEEPSEEK_API_KEY` | pago (baixo custo) | AGUARDANDO AUTENTICAÇÃO |
| Groq | OpenAI-compatível | `GROQ_API_KEY` | camada gratuita com limites | AGUARDANDO AUTENTICAÇÃO |
| OpenRouter | OpenAI-compatível | `OPENROUTER_API_KEY` | pago; alguns modelos gratuitos | AGUARDANDO AUTENTICAÇÃO |
| Hugging Face (Inference Providers) | OpenAI-compatível | `HF_TOKEN` | créditos limitados | AGUARDANDO AUTENTICAÇÃO |
| Claude Code (assistente de desenvolvimento) | este ambiente | já em uso | conforme seu plano | OPERACIONAL (como ferramenta de desenvolvimento) |
| ElevenLabs (voz) | preparado em `[media.elevenlabs]` | chave | pago (há plano gratuito limitado) | PENDENTE DE INVESTIMENTO |
| Kling AI (vídeo generativo) | preparado | chave | pago | PENDENTE DE INVESTIMENTO |
| Leonardo AI (imagens) | preparado | chave | pago (créditos gratuitos diários limitados) | PENDENTE DE INVESTIMENTO |
| OpenAI Realtime (voz em tempo real) | preparado | chave | pago | PENDENTE DE INVESTIMENTO |

Os modelos padrão em `providers.toml` são sugestões; confirme nomes e preços oficiais antes de habilitar.
Para ativar um provedor: (1) coloque a chave no `.env`; (2) adicione o nome em `JARVIS_ENABLED_PROVIDERS`;
(3) informe `price_in`/`price_out` reais e um orçamento > 0 se ele for pago. Sem isso, o roteador bloqueia.

## Redes sociais (somente APIs oficiais)
| Plataforma | API oficial | O que permite | Requer | Status / alternativa legítima hoje |
|---|---|---|---|---|
| TikTok (prioridade) | Login Kit + Display API | dados do perfil e vídeos do próprio usuário | App no TikTok for Developers + OAuth | AGUARDANDO APROVAÇÃO. Hoje: importar exportações do TikTok Studio |
| TikTok | Content Posting API | publicar vídeos | App auditado pela TikTok (sem auditoria, só posts privados) | AGUARDANDO APROVAÇÃO. Hoje: operação assistida |
| TikTok Shop | Partner/Affiliate APIs | produtos, pedidos, afiliados | Conta Shop + aprovação | AGUARDANDO APROVAÇÃO |
| YouTube | Data API v3 + Analytics/Reporting APIs | upload, metadados, métricas, comentários | Projeto Google Cloud (gratuito) + OAuth; cota diária | AGUARDANDO AUTENTICAÇÃO |
| Instagram | Instagram Graph API (Insights, publicação, comentários) | Reels, métricas | Conta Profissional + app Meta + revisão de permissões | AGUARDANDO APROVAÇÃO |
| Meta Business Suite | Graph API | páginas, agendamento | app Meta | AGUARDANDO APROVAÇÃO |

Sem API para algo? Usamos importação de relatórios (CSV/XLSX) ou operação assistida, **nunca** raspagem ou automação de navegador contra os termos das plataformas.
Políticas a consultar antes de publicar: Diretrizes da Comunidade e regras do Creator Rewards (TikTok), Políticas de monetização do YouTube (conteúdo reutilizado), Diretrizes de recomendação do Instagram.

## Produtividade (Google)
Gmail, Drive, Docs, Sheets, Calendar e Contacts: disponíveis como **conectores oficiais do Claude** (OAuth, você controla o acesso). Não conectados. AGUARDANDO AUTENTICAÇÃO.

## Infraestrutura
GitHub: conectado (repositório privado `devashra/jarvis`). Supabase, Vercel, Cloudflare: MCPs oficiais preparados e desativados (`config/mcp.disabled.json`). Nenhuma conta criada.
