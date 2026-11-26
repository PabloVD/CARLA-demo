#!/usr/bin/env bash
# V5.3 extra - record the three Inverted AI behaviour scenarios on Town10 and list their events.
#
#   bash v53_iai_behaviors.sh                 # stall, dense, lightsoff (~4 min of API time each)
#   MODES="stall" STEPS=600 bash v53_iai_behaviors.sh
#
# Then pick moments from captures/v53_iai_behaviors/<mode>.events.txt and film them, e.g.
#   python3 replay_capture.py --log $PWD/../captures/v53_iai_behaviors/stall.log --view stall \
#       --start 5 --seconds 20 --clip ../clips/V5.3d_stall_iai.mp4
#   python3 v53b_tm_stall.py --clip ../clips/V5.3d_stall_tm.mp4
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh" >/dev/null
source "$CARLA_ROOT/Skills/python-api/invertedai-traffic/scripts/env.sh" >/dev/null   # IAI_PY, key from .env
OUT="$HERE/../captures/v53_iai_behaviors"; mkdir -p "$OUT"

MAP=$(python3 -c "import carla;c=carla.Client('localhost',$CARLA_PORT);c.set_timeout(30);print(c.get_world().get_map().name.split('/')[-1])")
SYNC=$(python3 -c "import carla;c=carla.Client('localhost',$CARLA_PORT);c.set_timeout(30);print(c.get_world().get_settings().synchronous_mode)")
[ "$SYNC" = "False" ] || { echo "FAIL the world is synchronous: another client owns the clock. Stop it first."; exit 2; }
if [ "$MAP" != "Town10HD_Opt" ]; then
  echo "[v5.3x] loading Town10HD_Opt (was $MAP)"
  python3 -c "import carla;c=carla.Client('localhost',$CARLA_PORT);c.set_timeout(600);c.load_world('Town10HD_Opt')"
fi

for m in ${MODES:-stall dense lightsoff}; do
  echo "[v5.3x] === $m ==="
  "$IAI_PY" "$HERE/v53_iai_behaviors.py" "$m" --steps "${STEPS:-450}" --record "$OUT/$m.log" 2>&1 \
    | grep -v "Commercial access denied" | tee "$OUT/$m.run.txt"
  python3 "$HERE/iai_events.py" "$OUT/$m.csv" > "$OUT/$m.events.txt"
  head -2 "$OUT/$m.events.txt"
done
echo "[v5.3x] events in $OUT/*.events.txt"
