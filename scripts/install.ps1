# Instalador do JARVIS para Windows 10/11 (PowerShell). IDEMPOTENTE.
# STATUS: NÃO TESTADO em Windows real (preparado na nuvem). Recomendação: usar WSL2 + scripts/install.sh.
# Não cria contas nem pede credenciais. Executar:  powershell -ExecutionPolicy Bypass -File scripts\install.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function WingetInstall($id) { winget install --id $id -e --accept-source-agreements --accept-package-agreements --silent }

Write-Host "[jarvis] 1/5 Ferramentas base (winget)"
if (-not (Have git))    { WingetInstall "Git.Git" }
if (-not (Have node))   { WingetInstall "OpenJS.NodeJS.LTS" }
if (-not (Have ffmpeg)) { WingetInstall "Gyan.FFmpeg" }
if (-not (Have uv))     { WingetInstall "astral-sh.uv" }
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
if (-not (Have pnpm))   { npm install -g pnpm@10.28.0 }

Write-Host "[jarvis] 2/5 Dependências Python e Node"
uv python install 3.13
uv sync --frozen
pnpm install --frozen-lockfile

Write-Host "[jarvis] 3/5 Modelos locais (SHA-256 verificado)"
function Get-Model($dst, $url, $sha) {
  if ((Test-Path $dst) -and ((Get-FileHash $dst -Algorithm SHA256).Hash.ToLower() -eq $sha)) { Write-Host "ok $dst"; return }
  New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
  Invoke-WebRequest -Uri $url -OutFile "$dst.part"
  if ((Get-FileHash "$dst.part" -Algorithm SHA256).Hash.ToLower() -ne $sha) { throw "checksum inválido: $dst" }
  Move-Item -Force "$dst.part" $dst
}
$K = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
Get-Model "models/kokoro/kokoro-v1.0.onnx" "$K/kokoro-v1.0.onnx" "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"
Get-Model "models/kokoro/voices-v1.0.bin" "$K/voices-v1.0.bin" "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"
$M = "https://storage.googleapis.com/mediapipe-models"
Get-Model "models/mediapipe/blaze_face_short_range.tflite" "$M/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite" "b4578f35940bf5a1a655214a1cce5cab13eba73c1297cd78e1a04c2380b0152f"
Get-Model "models/mediapipe/efficientdet_lite0.tflite" "$M/object_detector/efficientdet_lite0/int8/latest/efficientdet_lite0.tflite" "0720bf247bd76e6594ea28fa9c6f7c5242be774818997dbbeffc4da460c723bb"
$env:HF_HUB_DISABLE_XET = "1"
uv run python -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small', local_dir='models/faster-whisper-small')"

Write-Host "[jarvis] 4/5 Skills e material de teste"
uv run python scripts/build_skills.py
uv run python scripts/make_test_assets.py

Write-Host "[jarvis] 5/5 Verificação"
uv run pytest -q -x tests/test_agents.py tests/test_security.py
Write-Host "[jarvis] Pronto."
