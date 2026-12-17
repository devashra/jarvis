#!/usr/bin/env bash
# Auditoria de segurança completa do JARVIS. Resultados em reports/.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
RULES="${SEMGREP_RULES:-$HOME/.cache/jarvis/semgrep-rules}"
status=0
echo "== Ruff";        uv run ruff check jarvis tests scripts apps/science || status=1
echo "== MyPy";        uv run mypy jarvis || status=1
echo "== Bandit";      uv run bandit -q -r jarvis -ll -f json -o reports/bandit.json || status=1
echo "== pip-audit";   uv export --format requirements-txt --no-hashes -q > reports/requirements.txt
                       # orjson 3.13.0: sem versão corrigida publicada; risco aceito e monitorado (ver SECURITY_AUDIT.md)
                       uv run pip-audit -r reports/requirements.txt --no-deps --disable-pip -f json -o reports/pip-audit.json \
                         --ignore-vuln PYSEC-2026-4403 --ignore-vuln PYSEC-2026-4404 --ignore-vuln PYSEC-2026-4405 --ignore-vuln PYSEC-2026-4406 || status=1
echo "== pnpm audit";  pnpm audit --audit-level moderate || status=1
echo "== Gitleaks";    gitleaks git . --no-banner --config .gitleaks.toml -r reports/gitleaks.json || status=1
                       gitleaks dir . --no-banner --config .gitleaks.toml -r reports/gitleaks-dir.json || status=1
echo "== Semgrep";     if [ -d "$RULES" ]; then
                         semgrep scan --metrics=off --disable-version-check --error \
                           --config "$RULES/python" --config "$RULES/typescript" --config "$RULES/generic/secrets" \
                           --severity ERROR --json -o reports/semgrep.json jarvis apps/web/components apps/web/lib apps/web/app apps/studio/src scripts || status=1
                       else echo "regras do Semgrep ausentes: rode scripts/install.sh"; fi
echo "== Trivy";       trivy fs --quiet --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --exit-code 1 \
                         --skip-dirs .venv --skip-dirs node_modules --skip-dirs models --skip-dirs output --skip-dirs apps/web/.next \
                         --skip-dirs .claude/skills --skip-dirs .cache \
                         --format json -o reports/trivy.json . || status=1
# Skills de terceiros: os lockfiles dos kits delas nunca são instalados pelo JARVIS. Scan informativo,
# não bloqueia; atualize as dependências do kit antes de rodar o npm/pip install dele.
echo "== Trivy (skills de terceiros, informativo)"
trivy fs --quiet --scanners vuln --severity HIGH,CRITICAL --format table .claude/skills 2>/dev/null \
  | grep -E "^\S+ \(|Total:" | head -20 || true
echo "Resultado: $([ $status -eq 0 ] && echo APROVADO || echo 'HÁ PENDÊNCIAS (ver reports/)')"
exit $status
