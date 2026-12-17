#!/usr/bin/env bash
# Instala as skills de animação e vídeo de terceiros em .claude/skills, cada uma fixada num commit auditado.
# Idempotente: pula a skill que já está no commit certo. Não executa nenhum script dos repositórios.
# Uso: bash scripts/install_skills.sh [--force]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS="$ROOT/.claude/skills"
CACHE="${JARVIS_VENDOR_DIR:-$ROOT/.cache/vendor}"
FORCE="${1:-}"
mkdir -p "$SKILLS" "$CACHE"

# repo | commit auditado | caminho no repo | nome da skill | exclusões extras (separadas por vírgula)
LOCK=(
  "NiazMorshed2007/reanimate|3f7a55a2986a84ca2173e86ee9127eefe31d046d|skills/reanimate|reanimate|"
  "LottieFiles/motion-design-skill|d77a9fc8cb371cab1ba5420df5bfd232cd14c9bb|skills/motion-design|motion-design|"
  "Tejashmakwana/motionmaxxing|8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c|.|motionmaxxing|docs"
  "Leonxlnx/cinetic|ba59853731b5c1a8053fcdc979120f62921ce040|skills/cinetic|cinetic|"
  "Leonxlnx/cinetic|ba59853731b5c1a8053fcdc979120f62921ce040|skills/cinetic-studio|cinetic-studio|"
  "alchaincyf/huashu-art-motion|ca7faa69ef7fd4e811a097ed4363d04810767157|.|huashu-art-motion|tests"
  "alexgreensh/anidoodle|4c782c89199ed27ab6394b9b1a744eb61e9fc159|skills/anidoodle|anidoodle|"
  "vercel-labs/skills|aa68c188ed117887708f51c7cc051a837e2f955f|skills/find-skills|find-skills|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/hyperframes|hyperframes|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/hyperframes-cli|hyperframes-cli|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/hyperframes-registry|hyperframes-registry|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/reverse-any-video|reverse-any-video|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/remotion-to-hyperframes|remotion-to-hyperframes|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/media-use|media-use|"
  "heygen-com/hyperframes|684f4738c20d1178d68cce5dccf63eb23a5266f8|skills/style-sampling|style-sampling|"
  "Vincentwei1021/mg-styles-15|d3b1e16f0a450c3d265ff8d583aabbeff8cc3908|.|mg-styles-15|videos,docs,assets"
)
BLENDER_REPO="EL4CTEO/blender-skills"
BLENDER_COMMIT="164b01d081a3a45920402b527c0dddb4b02a3b14"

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

install_one() { # origem nome commit exclusões
  local src=$1 name=$2 commit=$3 excl=$4 dest="$SKILLS/$2"
  if [ -f "$dest/.jarvis-pin" ] && [ "$(cat "$dest/.jarvis-pin")" = "$commit" ] && [ "$FORCE" != "--force" ]; then
    echo "  [ok] $name"; return
  fi
  local args=(--exclude=.git --exclude=node_modules --exclude='*.mp4' --exclude='*.mov')
  IFS=',' read -ra extra <<<"$excl"
  for e in "${extra[@]}"; do [ -n "$e" ] && args+=("--exclude=./$e"); done
  [ -d "$dest" ] && find "$dest" -mindepth 1 -delete
  mkdir -p "$dest"
  (cd "$src" && tar "${args[@]}" -cf - .) | (cd "$dest" && tar -xf -)
  echo "$commit" >"$dest/.jarvis-pin"
  [ -f "$dest/SKILL.md" ] || cp "$ROOT/config/skills/$name.SKILL.md" "$dest/SKILL.md"
  echo "  [instalada] $name"
}

echo "Skills de animação (commits fixados):"
for row in "${LOCK[@]}"; do
  IFS='|' read -r repo commit path name excl <<<"$row"
  dir=$(fetch "$repo" "$commit")
  install_one "$dir/$path" "$name" "$commit" "$excl"
done
dir=$(fetch "$BLENDER_REPO" "$BLENDER_COMMIT")
for s in "$dir"/skills/*/; do install_one "$s" "$(basename "$s")" "$BLENDER_COMMIT" ""; done
echo "Pronto. A telemetria do HyperFrames fica desligada por HYPERFRAMES_NO_TELEMETRY=1 e DO_NOT_TRACK=1 no .env."
