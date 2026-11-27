#!/usr/bin/env bash
# V5.3a/b - Inverted AI traffic in Town10 through the invertedai-traffic skill, recorded,
# then filmed and compared with the Traffic Manager.
#
#   bash v53_invertedai.sh            # record + backup clips
#   LIVE_ONLY=1 bash v53_invertedai.sh    # just the live take (watch it in the server window; Ctrl+C stops)
#
# The key comes from the git-ignored .env at the CARLA root, read by the skill's env.sh
# (Skills/python-api/invertedai-traffic, Step 0). Nothing is exported and nothing is printed.
#
# 1. records 60 s of Inverted AI traffic with the skill's client (30 cars around the central
#    junction, seed 7, the CARLA recorder on);
# 2. replays the recording through the 'junction' and 'aerial' cameras (replay_capture.py:
#    the replayer needs no key);
# 3. builds the side-by-side V5.3b: Traffic Manager on the left (v53b_tm_side.py, cars only,
#    like the skill), Inverted AI on the right.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh"
SKILL="$CARLA_ROOT/Skills/python-api/invertedai-traffic/scripts"
source "$SKILL/env.sh"                       # sets IAI_PY, reads IAI_API_KEY from .env

if [ "${LIVE_ONLY:-0}" = "1" ]; then
  exec "$IAI_PY" "$SKILL/iai_client.py" --port "$CARLA_PORT" run -n "${N:-30}" --hold
fi

OUT="$HERE/../captures/v53_iai"; CLIPS="$HERE/../clips"
mkdir -p "$OUT" "$CLIPS"
LOG="$OUT/iai_skill.log"
"$IAI_PY" "$SKILL/iai_client.py" --port "$CARLA_PORT" run -n "${N:-30}" --seed "${SEED:-7}" \
    --steps "${STEPS:-600}" --record "$LOG" 2>&1 | tee "$OUT/iai_skill_run.txt"
[ -s "$LOG" ] || { echo "FAIL no recording at $LOG"; exit 1; }

cd "$HERE"
python3 replay_capture.py --log "$LOG" --view junction --start 8 --seconds 40 \
    --clip "$CLIPS/V5.3b_right_iai_junction.mp4"
python3 replay_capture.py --log "$LOG" --view aerial --start 8 --seconds 40 \
    --clip "$CLIPS/V5.3a_iai_aerial.mp4"
python3 v53b_tm_side.py --walkers 0 --clip "$CLIPS/V5.3b_left_tm_junction.mp4"

F=$(fc-match -f '%{file}' 'DejaVu Sans:bold')
lbl() { echo "drawtext=fontfile=$F:text='$1':x=28:y=24:fontsize=40:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12"; }
ffmpeg -loglevel error -y -i "$CLIPS/V5.3b_left_tm_junction.mp4" -i "$CLIPS/V5.3b_right_iai_junction.mp4" \
  -filter_complex "[0:v]scale=960:540,$(lbl 'Traffic Manager (rules)')[l];[1:v]scale=960:540,$(lbl 'Inverted AI (learned)')[r];[l][r]hstack=inputs=2,pad=1920:1080:0:270:black[out]" \
  -map "[out]" -shortest -c:v libx264 -crf 18 -pix_fmt yuv420p -r 20 "$CLIPS/V5.3b_tm_vs_iai.mp4"
echo "[v5.3] clips: V5.3a_iai_aerial.mp4, V5.3b_tm_vs_iai.mp4; recording $LOG"
