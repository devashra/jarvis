#!/usr/bin/env bash
# Executa todos os testes automatizados do JARVIS.
set -uo pipefail
cd "$(dirname "$0")/.."
status=0
echo "== Pytest (Python)";      uv run pytest -q || status=1
echo "== TypeScript (studio)";  (cd apps/studio && npx tsc --noEmit) || status=1
echo "== Build (web)";          pnpm --filter @jarvis/web build || status=1
echo "== Vitest (web)";         pnpm --filter @jarvis/web test || status=1
echo "== Playwright (web)";     (cd apps/web && npx playwright test --project=desktop-chromium --project=iphone-emulado --reporter=line) || status=1
echo "Resultado: $([ $status -eq 0 ] && echo APROVADO || echo REPROVADO)"
exit $status
