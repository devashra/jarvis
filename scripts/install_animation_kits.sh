#!/usr/bin/env bash
# Instala os dois kits de estilos de animação (auditados em 17/12/2026), fixados num commit:
#   - artemnovitckii/claude-animation-skills (16 skills: minecraft, low-poly, roblox, ps2, graph...)
#   - deenukhan/animation-styles             (39 estilos Remotion: pixel art, brick toy, ukiyo-e...)
# Não roda o install.sh dos repositórios (ele cria links em ~/.claude/skills e baixa coisas de hosts bloqueados).
# Faz só a parte de dependências, sem scripts de instalação do npm, e adapta ao Chromium já instalado.
# Idempotente. Uso: bash scripts/install_animation_kits.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE="${JARVIS_VENDOR_DIR:-$ROOT/.cache/vendor}"
mkdir -p "$CACHE"

CAS_REPO="artemnovitckii/claude-animation-skills"
CAS_COMMIT="e225238a715e5533c0c8f1579eb159a2b849760a"
AST_REPO="deenukhan/animation-styles"
AST_COMMIT="7f7afbd4c5a216135e51be354cb245dcfabedb3a"
GSAP_VERSION="3.12.5"
GSAP_SHA256="28033e449a31ebcc396e5be8b13b63152bf03094288fb5867034321927bce087"  # dist/gsap.min.js do pacote npm

fetch() { # repo commit -> diretório do checkout
  local repo=$1 commit=$2 dir="$CACHE/${1//\//_}"
  if [ ! -d "$dir/.git" ]; then
    git init -q "$dir"
    git -C "$dir" remote add origin "https://github.com/$repo"
  fi
  if [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)" != "$commit" ]; then
    git -C "$dir" fetch -q --depth 1 origin "$commit"
    git -C "$dir" checkout -q --detach FETCH_HEAD
  fi
  [ "$(git -C "$dir" rev-parse HEAD)" = "$commit" ] || { echo "commit inesperado em $repo" >&2; exit 1; }
  echo "$dir"
}

say() { printf '\033[1m%s\033[0m\n' "$*"; }
command -v ffmpeg >/dev/null || { echo "ffmpeg ausente"; exit 1; }
command -v npm >/dev/null || { echo "Node.js 18+ ausente"; exit 1; }

# ---------- claude-animation-skills ----------
CAS=$(fetch "$CAS_REPO" "$CAS_COMMIT")
KIT="$CAS/kit"
say "claude-animation-skills @ ${CAS_COMMIT:0:7}: three.js e Playwright em kit/node_modules"
if [ ! -d "$KIT/node_modules/three" ] || [ ! -d "$KIT/node_modules/playwright" ]; then
  (cd "$KIT" && npm ci --ignore-scripts --no-audit --no-fund --silent)
fi

# GSAP: o setup original baixa do cdnjs (bloqueado aqui). O mesmo arquivo vem no pacote npm oficial.
if [ ! -s "$KIT/vendor/gsap.min.js" ]; then
  say "GSAP $GSAP_VERSION a partir do pacote npm oficial"
  tmp=$(mktemp -d)
  (cd "$tmp" && npm pack "gsap@$GSAP_VERSION" --silent >/dev/null && tar xzf "gsap-$GSAP_VERSION.tgz")
  mkdir -p "$KIT/vendor"
  echo "$GSAP_SHA256  $tmp/package/dist/gsap.min.js" | sha256sum -c --quiet
  cp "$tmp/package/dist/gsap.min.js" "$KIT/vendor/gsap.min.js"
  rm -rf "$tmp"
fi

# Chromium do Playwright 1.49 (chromium-1148): o download oficial vem de hosts bloqueados nesta nuvem.
# Se já existir um Chromium do Playwright mais novo (ex.: /opt/pw-browsers), monta uma pasta compatível com links.
COMPAT="$ROOT/.cache/pw-compat"
BASE="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
if ! (cd "$KIT" && PLAYWRIGHT_BROWSERS_PATH="$BASE" node -e "require('fs').accessSync(require('playwright').chromium.executablePath())" 2>/dev/null); then
  full=$(ls -d "$BASE"/chromium-*/chrome-linux*/ 2>/dev/null | sort -V | tail -1 || true)
  shell=$(ls "$BASE"/chromium_headless_shell-*/chrome-*linux*/chrome-headless-shell 2>/dev/null | sort -V | tail -1 || true)
  if [ -n "$full" ] && [ -n "$shell" ]; then
    say "Chromium compatível em .cache/pw-compat (links para $(dirname "$full"))"
    mkdir -p "$COMPAT/chromium-1148" "$COMPAT/chromium_headless_shell-1148/chrome-linux"
    ln -sfn "${full%/}" "$COMPAT/chromium-1148/chrome-linux"
    ln -sf "$shell" "$COMPAT/chromium_headless_shell-1148/chrome-linux/headless_shell"
    for d in "$COMPAT"/*/; do touch "$d/INSTALLATION_COMPLETE" "$d/DEPENDENCIES_VALIDATED"; done
  else
    say "baixando o Chromium do Playwright 1.49"
    (cd "$KIT" && npx --yes playwright install chromium)
  fi
fi

say "HyperFrames 0.8.34 (renderiza as skills rápidas; telemetria desligada)"
HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1 npx --yes hyperframes@0.8.34 --version >/dev/null

# ---------- animation-styles ----------
AST=$(fetch "$AST_REPO" "$AST_COMMIT")
say "animation-styles @ ${AST_COMMIT:0:7}: Remotion 4.0.534"
if [ ! -d "$AST/node_modules/remotion" ]; then
  (cd "$AST" && npm ci --ignore-scripts --no-audit --no-fund --silent)
fi
# O render.mjs não repassa opções ao Remotion; este patch local deixa escolher o navegador por variável.
if ! grep -q REMOTION_BROWSER_EXECUTABLE "$AST/remotion.config.ts"; then
  cat >>"$AST/remotion.config.ts" <<'EOF'
// JARVIS (patch local): usa o Chromium já instalado quando remotion.media não está acessível.
if (process.env.REMOTION_BROWSER_EXECUTABLE) Config.setBrowserExecutable(process.env.REMOTION_BROWSER_EXECUTABLE);
EOF
fi

mkdir -p "$ROOT/VideoStudio"/{projetos,roteiros,animacoes,audios,finalizados}
say "pronto. Antes de renderizar:  source scripts/anim_env.sh"
