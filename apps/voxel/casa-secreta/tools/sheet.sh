# sheet.sh out.jpg files... (6 por linha, 300 px)
out=$1; shift; n=$#; args=""; f=""; i=0
for x in "$@"; do args="$args -i $x"; f="$f[$i]scale=300:-1[v$i];"; i=$((i+1)); done
cols=6; rows=$(( (n+cols-1)/cols )); lay=""; for ((k=0;k<n;k++)); do c=$((k%cols)); r=$((k/cols)); lay="$lay${lay:+|}$((c*300))_$((r*533))"; done
ins=""; for ((k=0;k<n;k++)); do ins="$ins[v$k]"; done
ffmpeg -v error -y $args -filter_complex "$f${ins}xstack=inputs=$n:layout=$lay:fill=black" $out
