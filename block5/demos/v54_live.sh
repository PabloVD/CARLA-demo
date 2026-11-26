#!/usr/bin/env bash
# V5.4 live take - the navigation agent, built from the same skills the assistant uses:
#   1. spawn-vehicles  spawn --hold   30 cars on Traffic Manager autopilot (this process owns the clock)
#   2. spawn-vehicles  ego            a new ego on the north side of town (role_name=hero)
#   3. create-sensor   + read-sensor  a chase camera on the ego, shown live in a window
#   4. navigate-to     route --draw   the planned route drawn on the road
#                      go             BehaviorAgent drives the ego to the port (-105, 70)
#
#   bash v54_live.sh              # Ctrl+C (or the drive ending) cleans everything up
#   AGENT=basic bash v54_live.sh  # or BEHAVIOR=aggressive, cautious
#
# The equivalent prompts, in order:
#   "Put thirty cars driving around Town10."
#   "Spawn a new ego on the north side of town, put a chase camera on it and show me its view."
#   "Take the ego to the port."
set -uo pipefail
set -m   # job control: background holders get their own process group and receive the SIGINT below
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh" >/dev/null
SK="$CARLA_ROOT/Skills/python-api"
FROM="${FROM:-100,60,0.5}"
TO="${TO:--105,70,0.5}"              # the seafront by the pier (same point as the backup clip)
PIDS=()

cleanup() {
  trap - EXIT INT TERM
  echo "[v5.4] cleaning up"
  for p in "${PIDS[@]}"; do kill -INT "$p" 2>/dev/null; done   # holders restore the world in a finally
  for i in $(seq 20); do
    alive=0; for p in "${PIDS[@]}"; do kill -0 "$p" 2>/dev/null && alive=1; done
    [ $alive = 0 ] && break; sleep 0.5
  done
  for p in "${PIDS[@]}"; do kill -TERM "$p" 2>/dev/null; done   # e.g. the pygame window
  # restore asynchronous mode FIRST (in a synchronous world with no ticker a destroy never
  # applies), then remove the ego and anything attached to it; the holder removes its own cars
  python3 - <<'EOF'
import carla
c = carla.Client('localhost', 2000); c.set_timeout(20); w = c.get_world()
s = w.get_settings()
if s.synchronous_mode:
    s.synchronous_mode = False; s.fixed_delta_seconds = None; w.apply_settings(s)
heroes = [a for a in w.get_actors().filter('vehicle.*') if a.attributes.get('role_name') == 'hero']
hid = {h.id for h in heroes}
ids = [a.id for a in w.get_actors().filter('sensor.*') if a.parent and a.parent.id in hid] + list(hid)
c.apply_batch_sync([carla.command.DestroyActor(i) for i in ids], False)
print('[v5.4] removed %d (ego + its sensors); world asynchronous' % len(ids))
EOF
}
trap cleanup EXIT
trap "exit 130" INT TERM

# 1. background traffic (Traffic Manager), held by this process
python3 "$SK/spawn-vehicles/scripts/vehicles.py" spawn --count "${N:-30}" --safe --seed 7 --hold &
PIDS+=($!)
sleep 8
# 2. the ego
python3 "$SK/spawn-vehicles/scripts/vehicles.py" ego --at="$FROM" --filter "${EGO:-vehicle.lincoln.mkz}"
# 3. chase camera + live window
python3 "$SK/create-sensor/scripts/sensors.py" spawn --type camera.rgb --attach-to hero \
  --x -8 --z 3.5 --pitch -12 --attr image_size_x=1280 --attr image_size_y=720 --attr fov=90 --hold &
PIDS+=($!)
sleep 3
python3 "$SK/read-sensor/scripts/read_sensor.py" show --type sensor.camera.rgb --attached-to hero --seconds 0 &
PIDS+=($!)
# 4. route and drive
python3 "$SK/navigate-to/scripts/navigate.py" route --from="$FROM" --to="$TO" --draw --life 180
python3 "$SK/navigate-to/scripts/navigate.py" go --to="$TO" --role hero \
  --agent "${AGENT:-behavior}" --behavior "${BEHAVIOR:-normal}" --seconds "${SECONDS_MAX:-150}"
sleep 3
