# Operações — comandos, fluxos e protocolo

Todos os comandos rodam por `uv run python -m jarvis.cli ops <comando>` (o JARVIS executa; o Daniel só fala).
Linguagem natural é aceita: "me ache um vídeo vencedor de GTA" → Hunter GTA; "pausar gta" → pausar produção.

## Comandos com execução em código
| Comando | O que faz |
|---|---|
| `Hunter` / `Hunter Undefined` / `Hunter GTA` | busca, pontua (0–100) e responde só o título original exato por canal |
| `Hunter detalhes` | fonte, URL, autor, data, sinais, limitações e justificativa |
| `Próximo Hunter <canal>` | rejeita a escolha atual e promove a próxima reserva |
| `Roteiro` / `Produzir todos` / `Roteiro Undefined` / `Roteiro GTA` | cria as tarefas da rodada (4+3+3+1) sem duplicar; `--raiz <Videos Claude>`; `--longo-gta`; `--escolha canal=arquivo` |
| `validar <canal> <pasta>` (Revisar produção / Auditar qualidade) | ffprobe: quantidade, ≥70 s, 9:16, longo 480 s ± 1 quadro, thumbnail, TXT, duplicatas |
| `Status` · `Agentes` · `Mostrar memória` · `Mostrar evolução` · `Economizar tokens` | leitura do estado real |
| `Pausar produção` · `Continuar produção` · `Recuperar tarefa` | estado das tarefas (`t_…` ou canal) |
| `Reverter atualização <agente>` | volta o prompt do agente para a versão arquivada |
| `Consultar OpenAI` / `Segunda opinião` | ponte `codex exec` somente leitura (só se autenticado) |
| `hardware` · `codex-status` | inventário de máquina e da integração |
Os demais comandos da seção 17 (Analisar canais, Pesquisar tendências, Planejar semana, Gerar roteiro, Criar animação…)
devolvem a **rota**: quais subagentes e skills a sessão JARVIS abre. Lista completa: `jarvis/ops/commands.py`.

## Fluxo vertical (referência): Hunter → título → entrega manual → Roteiro → validação
1. `Hunter` recomenda (YouTube Data API, só metadados). Nunca baixa. Seleção fica salva por 7 dias.
2. O Daniel baixa o bruto e coloca em `<Canal>\Brutos`. Hook `.claude/hooks/bloquear_downloads.py` bloqueia yt-dlp.
3. `Roteiro`: ignora parciais (.part, .crdownload…), espera o tamanho estabilizar (2 leituras, 10 s), valida com
   ffprobe (vídeo, áudio, duração, resolução nativa), deduplica por impressão digital e aplica a ordem do perfil.
   Pasta vazia → WAITING_INPUT só naquele canal (os outros seguem). Bruto curto demais para o longo → cortes seguem e o
   longo fica pendente pedindo outro bruto. Repetir o comando retoma sem duplicar.
4. Grafo da rodada (`jarvis/ops/workflow.py`): destaques → 7 papéis → edição/render → thumbnail → QA → compliance → entrega.
5. `validar` antes de entregar. Renderização pesada com concorrência 1 (vaga `render`).

## Estados de tarefa
PENDING · WAITING_INPUT · RUNNING · WAITING_APPROVAL · BLOCKED · VALIDATING · COMPLETED · FAILED · CANCELLED · PAUSED.
Cada tarefa guarda ID, canal, objetivo, responsável, entradas, dependências, estado, progresso, tentativas (máx. 3,
hipótese diferente a cada uma), resultado, evidências, custos e próxima ação. Tudo em `_JARVIS/state/tasks.db`.

## Protocolo entre agentes (seção 14) — validado por `jarvis/ops/protocol.py`
```json
{"task_id":"","channel":"","agent":"","status":"","summary":"","artifacts":[],"evidence":[],"metrics":{},"issues":[],"next_action":"","requires_approval":false}
```
Resumo ≤ 600 caracteres; campos extras são rejeitados; detalhes longos vão para arquivo.

## Economia de tokens (ordem obrigatória)
cache → script determinístico → ferramenta local → modelo local → modelo barato (haiku: SEO, TXT, QA) → modelo avançado.
Transcrições e cenas por impressão digital; não reler arquivos inalterados; não reprocessar bruto concluído.

## Automações
Locais (dependem do PC ligado): monitor de Brutos — **desligado**; ligar só a pedido. Na nuvem: tarefas agendadas do Claude
(ex.: ROTEIRO à meia-noite) — já existentes, não alteradas. Relatório de sábado começa quando as contas forem conectadas.

## Painel
`uv run uvicorn jarvis.api.server:app` (127.0.0.1) → http://127.0.0.1:8000/ops/painel. Nunca expor na internet.
