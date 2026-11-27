#!/usr/bin/env bash
# V5.3d - TM vs Inverted AI from identical starting positions, side by side.
#   bash v53d_same_start.sh                  # N=30 SEED=7 STEPS=400 (40 s per run)
#   TAKE_CLOCK=1 bash v53d_same_start.sh     # if a dead client left the world synchronous
#   FILM_ONLY=1 START=23 FILM_SECS=30 bash v53d_same_start.sh   # re-film a window of the last run
#   NO_PARKED=0 keeps the map's parked cars (default hides them: Inverted AI cannot see them)
#   CAM=X,Y,Z,TX,TY,TZ [FOV=55] ...                            # a fixed camera pose instead of VIEW
#   (pick START with: python3 iai_windows.py ../captures/v53d/iai.csv ../captures/v53d/tm.csv --view junction --length 30)
# Both runs are recorded at the same 0.1 s step from one Inverted AI INITIALIZE, then filmed
# from the same 'junction' view with replay_capture.py (needs no key) and stacked.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh"
source "$CARLA_ROOT/Skills/python-api/invertedai-traffic/scripts/env.sh" >/dev/null
OUT="$HERE/../captures/v53d"; CLIPS="$HERE/../clips"; VIEW="${VIEW:-junction}"
SECS=$(( ${STEPS:-400} / 10 - 2 ))
mkdir -p "$OUT" "$CLIPS"
cd "$HERE"
[ -n "${FILM_ONLY:-}" ] || "$IAI_PY" -u v53d_same_start.py --out "$OUT" -n "${N:-30}" --seed "${SEED:-7}" --steps "${STEPS:-400}" \
    ${TAKE_CLOCK:+--take-clock} 2>&1 | grep -v "Commercial access denied" | tee "$OUT/run.txt"
if [ -n "${CAM:-}" ]; then CAMARG=(--cam="$CAM" --fov "${FOV:-55}"); else CAMARG=(--view "$VIEW"); fi
if [ "${NO_PARKED:-1}" = "1" ]; then CAMARG+=(--no-parked); fi   # Inverted AI drives through the map's parked cars
for side in iai tm; do
  [ -s "$OUT/$side.log" ] || { echo "FAIL no $OUT/$side.log"; exit 1; }
  python3 replay_capture.py --log "$OUT/$side.log" "${CAMARG[@]}" --start "${START:-0}" --seconds "${FILM_SECS:-$SECS}" \
      --warmup 0.5 --clip "$CLIPS/V5.3d_${side}_${VIEW}.mp4"
done
F=$(fc-match -f '%{file}' 'DejaVu Sans:bold')
lbl() { echo "drawtext=fontfile=$F:text='$1':x=28:y=24:fontsize=40:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12"; }
ffmpeg -loglevel error -y -i "$CLIPS/V5.3d_tm_${VIEW}.mp4" -i "$CLIPS/V5.3d_iai_${VIEW}.mp4" \
  -filter_complex "[0:v]scale=960:540,$(lbl 'Traffic Manager (rules)')[l];[1:v]scale=960:540,$(lbl 'Inverted AI (learned)')[r];[l][r]hstack=inputs=2,pad=1920:1080:0:270:black[out]" \
  -map "[out]" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -r 20 "$CLIPS/V5.3d_tm_vs_iai_same_start.mp4"
echo "[v5.3d] clip: $CLIPS/V5.3d_tm_vs_iai_same_start.mp4"
