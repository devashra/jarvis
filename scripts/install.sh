#!/usr/bin/env bash
# Instalador reproduzível e IDEMPOTENTE do ambiente JARVIS (Linux/Ubuntu e WSL2).
# Pode ser executado várias vezes: cada etapa verifica antes de agir.
# Não cria contas, não habilita cobranças e não pede credenciais.
#   bash scripts/install.sh            # tudo
#   SKIP_MODELS=1 bash scripts/install.sh
#   WITH_OLLAMA=1 bash scripts/install.sh   # IA local (≈2,6 GB + modelo ≈1,8 GB)
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
log() { printf '\n\033[1;36m[jarvis]\033[0m %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/jarvis"; mkdir -p "$CACHE"

log "1/9 Pacotes do sistema"
PKGS=(ffmpeg git curl zstd pkg-config libcairo2-dev libpango1.0-dev libegl1 libgles2 libgl1)
MISSING=(); for p in "${PKGS[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || MISSING+=("$p"); done
if [ ${#MISSING[@]} -gt 0 ]; then $SUDO apt-get update -q && $SUDO apt-get install -y -q --no-install-recommends "${MISSING[@]}"; else echo "ok"; fi

log "2/9 uv (Python) e Node/pnpm"
have uv || { pip install --user "uv==0.11.32" && export PATH="$HOME/.local/bin:$PATH"; }
have node || { echo "Instale Node.js 22 LTS (https://nodejs.org) e rode de novo."; exit 1; }
have pnpm || corepack enable pnpm 2>/dev/null || npm install -g pnpm@10.28.0

log "3/9 Dependências Python (uv.lock, quarentena de 7 dias)"
uv python install 3.13 >/dev/null 2>&1 || true
uv sync --frozen

log "4/9 Dependências Node (pnpm-lock.yaml)"
pnpm install --frozen-lockfile

log "5/9 Ferramentas de segurança (binários oficiais com checksum)"
TOOLS="$HOME/.local/bin"; mkdir -p "$TOOLS"; export PATH="$TOOLS:$PATH"
fetch_verified() { # repo versão arquivo checksums binário
  local repo=$1 ver=$2 file=$3 sums=$4 bin=$5 tmp; tmp=$(mktemp -d)
  curl -sSfL -o "$tmp/$file" "https://github.com/$repo/releases/download/v$ver/$file"
  curl -sSfL -o "$tmp/sums" "https://github.com/$repo/releases/download/v$ver/$sums"
  (cd "$tmp" && grep " $file\$\| \*$file\$\|  $file\$" sums | sha256sum -c -) && tar -xzf "$tmp/$file" -C "$TOOLS" "$bin"; rm -rf "$tmp"
}
have gitleaks || fetch_verified gitleaks/gitleaks 8.30.1 gitleaks_8.30.1_linux_x64.tar.gz gitleaks_8.30.1_checksums.txt gitleaks
have trivy || fetch_verified aquasecurity/trivy 0.77.0 trivy_0.77.0_Linux-64bit.tar.gz trivy_0.77.0_checksums.txt trivy
have semgrep || uv tool install semgrep
# EffectCraft (compositor de motion graphics em Rust, item 17 do kit de animação), binário oficial com checksum
EC=effectcraft-0.26.0-linux-x86_64
if ! have effectcraft-cli && [ "$(uname -m)" = x86_64 ]; then
  fetch_verified storytold/effectcraft 0.26.0 "$EC.tar.gz" SHA256SUMS.txt "$EC/bin/effectcraft-cli" && ln -sf "$TOOLS/$EC/bin/effectcraft-cli" "$TOOLS/effectcraft-cli"
fi
[ -d "$CACHE/semgrep-rules" ] || git clone -q --depth 1 https://github.com/semgrep/semgrep-rules "$CACHE/semgrep-rules"

log "6/9 Modelos de IA locais (gratuitos, verificados por SHA-256)"
get_model() { # destino url sha256
  local dst=$1 url=$2 sum=$3
  if [ -f "$dst" ] && echo "$sum  $dst" | sha256sum -c - >/dev/null 2>&1; then echo "ok $dst"; return; fi
  mkdir -p "$(dirname "$dst")"; curl -sSfL -o "$dst.part" "$url"
  echo "$sum  $dst.part" | sha256sum -c - && mv "$dst.part" "$dst"
}
if [ -z "${SKIP_MODELS:-}" ]; then
  K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
  get_model models/kokoro/kokoro-v1.0.onnx "$K/kokoro-v1.0.onnx" 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
  get_model models/kokoro/voices-v1.0.bin "$K/voices-v1.0.bin" bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
  M=https://storage.googleapis.com/mediapipe-models
  get_model models/mediapipe/blaze_face_short_range.tflite "$M/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite" b4578f35940bf5a1a655214a1cce5cab13eba73c1297cd78e1a04c2380b0152f
  get_model models/mediapipe/efficientdet_lite0.tflite "$M/object_detector/efficientdet_lite0/int8/latest/efficientdet_lite0.tflite" 0720bf247bd76e6594ea28fa9c6f7c5242be774818997dbbeffc4da460c723bb
  HF_HUB_DISABLE_XET=1 uv run python -c "
from huggingface_hub import snapshot_download
snapshot_download('Systran/faster-whisper-small', local_dir='models/faster-whisper-small')"
  echo "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671  models/faster-whisper-small/model.bin" | sha256sum -c -
fi

log "7/9 IA local opcional (Ollama)"
if [ -n "${WITH_OLLAMA:-}" ]; then
  if ! have ollama && [ ! -x /opt/ollama/bin/ollama ]; then
    curl -sSfL -o "$CACHE/ollama.tar.zst" https://github.com/ollama/ollama/releases/latest/download/ollama-linux-amd64.tar.zst
    $SUDO mkdir -p /opt/ollama && $SUDO tar --zstd -xf "$CACHE/ollama.tar.zst" -C /opt/ollama && rm "$CACHE/ollama.tar.zst"
  fi
  OLL=$(command -v ollama || echo /opt/ollama/bin/ollama)
  pgrep -f "ollama serve" >/dev/null || (OLLAMA_MODELS="$ROOT/models/ollama" nohup "$OLL" serve >/tmp/ollama.log 2>&1 &) ; sleep 3
  if ! "$OLL" list | grep -q jarvis-qwen3-1.7b; then
    HF_HUB_DISABLE_XET=1 uv run python -c "
from huggingface_hub import hf_hub_download
hf_hub_download('Qwen/Qwen3-1.7B-GGUF','Qwen3-1.7B-Q8_0.gguf',local_dir='models/gguf')"
    printf 'FROM ./Qwen3-1.7B-Q8_0.gguf\nPARAMETER temperature 0.6\n' > models/gguf/Modelfile
    (cd models/gguf && "$OLL" create jarvis-qwen3-1.7b -f Modelfile && rm -f Qwen3-1.7B-Q8_0.gguf)
  fi
else echo "pulado (use WITH_OLLAMA=1)"; fi

log "8/9 Material de teste sintético e Skills do projeto"
[ -f assets/test/synthetic_16x9.mp4 ] || { [ -n "${SKIP_MODELS:-}" ] || uv run python scripts/make_test_assets.py; }
[ -f assets/test/opencv_vtest.avi ] || curl -sSfL -o assets/test/opencv_vtest.avi https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/vtest.avi
uv run python scripts/build_skills.py
bash scripts/install_skills.sh
bash scripts/install_animation_kits.sh   # 55 estilos (docs/ANIMATION_STYLES.md)
# Ferramentas de animação opcionais (ver docs/ANIMATION_TOOLKIT.md)
if [ -n "${WITH_BLENDER:-}" ]; then uv sync --group blender; fi
if [ -n "${WITH_WHISPERX:-}" ] && ! have whisperx; then
  UV_EXCLUDE_NEWER=2026-12-09T00:00:00Z uv tool install whisperx==3.8.6 --python 3.13 \
    --index https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
fi
if have claude; then
  claude plugin marketplace add anthropics/claude-plugins-official --scope project >/dev/null 2>&1 || true
  for p in superpowers frontend-design context7 security-guidance plugin-dev agent-sdk-dev skill-creator \
           code-review code-simplifier pr-review-toolkit feature-dev mcp-server-dev; do
    claude plugin install "$p@claude-plugins-official" --scope project >/dev/null 2>&1 && echo "plugin ok: $p" || echo "plugin falhou: $p"
  done
else echo "Claude Code não encontrado: plugins declarados em .claude/settings.json serão oferecidos ao abrir o projeto."; fi

log "9/9 Verificação rápida"
uv run python -m jarvis.cli providers >/dev/null && echo "CLI ok"
uv run pytest -q -x tests/test_agents.py tests/test_security.py
log "Pronto. Próximos passos: bash scripts/run_all_tests.sh  |  bash scripts/security_scan.sh"
