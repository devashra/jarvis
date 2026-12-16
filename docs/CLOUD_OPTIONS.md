# CLOUD_OPTIONS — opções gratuitas de nuvem (pesquisa de 16/12/2026)

Nenhuma conta foi criada. Limites mudam: confirme na página oficial antes de assinar.

| Serviço | Camada gratuita (resumo) | Restrições importantes | Cartão? | Uso sugerido no JARVIS |
|---|---|---|---|---|
| **GitHub** (já em uso) | Repositórios privados ilimitados; Actions com cota mensal de minutos para repos privados | Minutos acima da cota são cobrados só se houver limite de gasto > 0 (padrão 0) | não | Código, CI, backups do código |
| **Cloudflare Workers/Pages** | Workers: 100 mil requisições/dia, 10 ms de CPU cada; Pages: estáticos ilimitados, 500 builds/mês | Acima do limite: erro até meia-noite UTC (sem cobrança) | não | Hospedar a interface (PWA) e endpoints leves; uso comercial permitido |
| **Vercel Hobby** | 100 GB de transferência, 1 M de invocações/mês | **Somente uso pessoal, não comercial** | não | Protótipos; para os negócios monetizados use Cloudflare ou plano pago |
| **Oracle Cloud Always Free** | Ampere A1: 2 OCPU + 12 GB RAM no total (até 2 VMs); 200 GB de disco; 10 TB/mês de saída; 20 GB de objetos | Instâncias ociosas por 7 dias (CPU, rede e memória < 20%) podem ser recuperadas; cadastro pede cartão para verificação | sim (verificação) | Servidor da API, filas, Ollama com modelos pequenos |
| **Supabase Free** | 2 projetos; 500 MB de banco; 1 GB de arquivos; 5 GB de egress; 50 mil usuários/mês no Auth | Projeto pausa após 1 semana sem atividade | não | Postgres + pgvector + Auth (OAuth) |
| **Neon Free** | 1 GB por projeto (20 GB no total); 100 CU-horas/projeto/mês; 5 GB de transferência | Suspende após 5 min ocioso (religa sozinho); excedeu transferência ⇒ suspenso | não | Postgres serverless (alternativa ao Supabase) |
| **Render Free** | Web service 512 MB, 750 h/mês | Dorme após 15 min; Postgres grátis expira em 30 dias; "não use em produção" | não | Testes |
| **Fly.io** | Sem cartão: US$ 1 por 7 dias; com cartão: US$ 5/mês | Acima de US$ 5 cobra o mês inteiro | sim | Não recomendado com orçamento R$ 0 |
| **Hugging Face** | Download de modelos abertos (sem login, com limite por IP) | Login aumenta o limite | não | Modelos Whisper, embeddings, GGUF |

## Arquitetura recomendada (custo R$ 0, migrável)
1. **Interface:** Next.js exportável → Cloudflare Pages (HTTPS automático, funciona no Safari do iPhone como PWA).
2. **API + agentes:** contêiner Docker (`Dockerfile`) numa VM Oracle Always Free (ARM) **ou** neste ambiente de nuvem.
3. **Banco:** começar no SQLite (já funciona); migrar para Supabase/Neon (Postgres + pgvector) trocando a URL de conexão.
4. **Filas/agendamentos:** Valkey no Compose + cron/GitHub Actions agendadas.
5. **IA:** Ollama local para tarefas privadas/baratas; APIs pagas só com orçamento aprovado.
6. **Backups:** código no GitHub; banco com `pg_dump` agendado para armazenamento de objetos (Oracle 20 GB / Cloudflare R2).

Tudo é containerizado e configurado por variáveis de ambiente: mudar para uma máquina mais potente (ou GPU) não exige reescrever o projeto.

Fontes: [Oracle Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm), [Supabase pricing](https://supabase.com/docs/pricing), [Neon Free plan](https://neon.com/docs/introduction/free-plan), [comparativo de camadas gratuitas, set/2026](https://flaviocopes.com/hosting-free-tiers/), [Vercel Hobby](https://vercel.com/docs/plans/hobby).
