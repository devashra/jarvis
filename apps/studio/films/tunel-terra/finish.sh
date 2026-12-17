#!/usr/bin/env bash
# Acabamento: EffectCraft (grade dos quadros 3D) -> Remotion (camadas + áudio) -> MP4 PT e EN
set -euo pipefail
E=/tmp/ec/effectcraft-0.26.0-linux-x86_64/bin/effectcraft-cli
S=/home/user/jarvis-src/apps/studio
G=/home/user/render/graded
rm -rf $G; mkdir -p $G
python3 /home/user/film/effectcraft/make_grade.py /home/user/render/final /home/user/render/grade.ecproj > /home/user/render/grade.jsx
$E script /home/user/render/grade.jsx
$E --project /home/user/render/grade.ecproj render --comp grade --format png --out $G/g_.png --quality best 2>&1 | tail -2
ls $G | head -3; ls $G | wc -l
rm -rf $S/public/tt/frames; mkdir -p $S/public/tt/frames
for f in $G/g__*.png; do n=$(basename $f .png); n=${n#g__}; cp $f $S/public/tt/frames/f_$(printf %04d $((10#$n))).png; done
cd $S
for L in PT EN; do
  REMOTION_BROWSER=/usr/bin/google-chrome npx remotion render TunelTerra$L /home/user/render/tunel_terra_${L}.mp4 --codec=h264 --crf=16 --audio-bitrate=192k --log=error
done
