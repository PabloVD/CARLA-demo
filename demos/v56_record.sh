#!/usr/bin/env bash
# V5.6 - record ScenarioRunner scenarios with the autopilot ego, one clip each.
#   bash v56_record.sh OppositeVehicleRunningRedLight_1 StaticCutIn_1 ...
# Writes captures/v56_<name>/ (criteria txt/json + summary.txt) and clips/src/V5.6_<name>.mp4.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh"
SR="$CARLA_ROOT/Skills/scenario-runner/run-scenario"
export PYTHON=$DEMO_PY
source "$SR/scripts/env.sh" >/dev/null
mkdir -p "$DEMO_ROOT/clips/src"
for name in "$@"; do
  out="$DEMO_ROOT/captures/v56_$name"; mkdir -p "$out"
  echo "=== $name"
  ( cd "$SR" && OUTPUT=1 FILE=1 JSON=1 OUTPUT_DIR="$out" TIMEOUT=300 bash scripts/run_scenario.sh "$name" > "$out/run.txt" 2>&1 ) &
  sr=$!
  python3 "$HERE/v56_ego_driver.py" --wait 400 --clip "$DEMO_ROOT/clips/src/V5.6_$name.mp4" > "$out/ego.txt" 2>&1
  wait $sr
  grep -E "GLOBAL RESULT|SUCCESS|FAILURE" "$out/run.txt" | tail -12
  "$DEMO_PY" "$SR/../analyze-scenario-results/scripts/analyze_results.py" summary "$out"/*.json > "$out/summary.txt" 2>&1
  head -20 "$out/summary.txt"
  sleep 5
done
