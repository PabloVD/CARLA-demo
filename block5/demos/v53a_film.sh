#!/usr/bin/env bash
# V5.3a - film the three chosen windows of the Inverted AI 'flow' recording and join them.
#   bash v53a_film.sh            # parked cars hidden (Inverted AI drives through them otherwise)
#   NO_PARKED=0 bash v53a_film.sh
# Windows picked with iai_windows.py on captures/v53_iai_flow/flow.csv (2026-11-25).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh"
C="$HERE/../captures/v53_iai_flow"; OUT="$HERE/../clips/V5.3a_iai_flow.mp4"
P=(); [ "${NO_PARKED:-1}" = "1" ] && P=(--no-parked)
cd "$HERE"
i=0
for spec in "1 -109,174,60,-60,125,0 46" "2 -110,5,60,-110,75,0 69" "4 -1,-9,60,-50,40,0 1.0"; do
  set -- $spec
  python3 replay_capture.py --log "$C/flow.log" --cam="$2" --fov 50 --start "$3" --seconds 7 --warmup 1 \
      "${P[@]}" --clip "$C/cand$1.mp4"
done
ffmpeg -v error -y -i "$C/cand1.mp4" -i "$C/cand2.mp4" -i "$C/cand4.mp4" -filter_complex \
  "[0:v]settb=1/20,fps=20[a];[1:v]settb=1/20,fps=20[b];[2:v]settb=1/20,fps=20[c];[a][b]xfade=transition=fade:duration=0.6:offset=6.4[ab];[ab][c]xfade=transition=fade:duration=0.6:offset=12.8,format=yuv420p[out]" \
  -map "[out]" -c:v libx264 -crf 18 -r 20 "$OUT"
echo "[v5.3a] clip: $OUT"
