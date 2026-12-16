# COST_CONTROL — controle de custos

**Gasto atual: R$ 0,00.** Nenhum serviço pago contratado, nenhuma cobrança automática habilitada, nenhuma conta externa criada.

## Mecanismo técnico (testado)
- `JARVIS_MONTHLY_BUDGET_BRL=0` (padrão). O roteador (`jarvis/llm/router.py`) consulta `CostLedger.authorize()` antes de cada chamada.
- Preço desconhecido ⇒ tratado como **pago** ⇒ bloqueado com orçamento 0.
- Cada chamada é registrada em `data/costs.db` (provedor, modelo, tokens, custo em R$).
- Testes automatizados: `test_budget_blocks_unknown_price_when_zero`, `test_budget_blocks_when_estimate_exceeds`,
  `test_router_never_uses_unauthorized_or_paid_providers` (chave presente mas provedor não habilitado ⇒ não usado).
- Consultar: `uv run python -m jarvis.cli costs`.

## Recursos gratuitos em uso
Ollama + Qwen3 (IA local), faster-whisper, Kokoro, MediaPipe, FastEmbed, Remotion (licença gratuita para indivíduos e
empresas de até 3 pessoas), Manim, FFmpeg, toda a pilha open source, GitHub (repo privado), este ambiente de nuvem.

## Recursos pagos mantidos desativados
APIs Claude, OpenAI (GPT/Codex/Realtime), DeepSeek, OpenRouter (modelos pagos), ElevenLabs, Kling, Leonardo; planos pagos
de Supabase/Vercel/Cloudflare/Oracle; licença comercial do Remotion (necessária só se a empresa passar de 3 pessoas).

## Custos futuros possíveis (estimativas a confirmar nas páginas oficiais)
| Item | Quando passa a custar |
|---|---|
| APIs de LLM | Ao habilitar qualquer provedor pago (cobrança por token) |
| Remotion | Empresa com 4+ pessoas, ou renderização em nuvem (Lambda) |
| Hospedagem | Ao exceder camadas gratuitas (ver CLOUD_OPTIONS.md) |
| GitHub Actions | Acima da cota mensal de minutos em repositório privado (bloqueado por padrão com limite de gasto 0) |
| Vozes/vídeo generativo | Ao habilitar ElevenLabs, Kling, Leonardo |

## Regras
1. Nenhuma ação que gere custo sem aprovação explícita do Daniel, com valor estimado.
2. Antes de aumentar o orçamento, definir teto mensal e alertas.
3. Revisar este documento mensalmente (skill `jarvis-cost-controller`).
