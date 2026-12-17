#!/usr/bin/env bash
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
P=${PROJ:?defina PROJ com a pasta do projeto}
export KIT_NM=$ROOT/.cache/vendor/artemnovitckii_claude-animation-skills/kit/node_modules PLAYWRIGHT_BROWSERS_PATH=$ROOT/.cache/pw-compat
cd $P; mkdir -p seg
N=$(python3 -c "import json,math;print(math.ceil(json.load(open('timeline.json'))['duration']*30))")
W=3; S=$(( (N+W-1)/W ))
for ((i=0;i<W;i++)); do a=$((i*S)); b=$(( (i+1)*S < N ? (i+1)*S : N )); node $(dirname "$0")/render.mjs web video seg/seg$i.mp4 $a $b > seg/log$i.txt 2>&1 & done
wait
for ((i=0;i<W;i++)); do echo "file '$P/seg/seg$i.mp4'"; done > seg/list.txt
ffmpeg -v error -y -f concat -safe 0 -i seg/list.txt -c copy silent.mp4 && echo FEITO
