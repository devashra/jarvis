# Variáveis para renderizar com os kits de estilos. Uso: source scripts/anim_env.sh
_JR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1
export ANIM_CAS="$_JR/.cache/vendor/artemnovitckii_claude-animation-skills"   # 16 skills (HyperFrames/three.js)
export ANIM_AST="$_JR/.cache/vendor/deenukhan_animation-styles"               # 39 estilos (Remotion)
# Playwright 1.49 do kit: usa a pasta compatível quando ela existe (nuvem sem acesso ao CDN do Playwright)
[ -d "$_JR/.cache/pw-compat" ] && export PLAYWRIGHT_BROWSERS_PATH="$_JR/.cache/pw-compat"
# Remotion: Chromium completo (o headless shell não confia no certificado do proxy desta nuvem)
for _b in /usr/bin/google-chrome /usr/bin/chromium /usr/bin/chromium-browser; do
  [ -x "$_b" ] && { export REMOTION_BROWSER_EXECUTABLE="$_b"; break; }
done
# Motores three.js (zach-d-films, stick-figure): WebGL por software quando não há GPU
command -v nvidia-smi >/dev/null || export GL=swiftshader
unset _JR _b
