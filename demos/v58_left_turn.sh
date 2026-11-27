#!/usr/bin/env bash
# V5.8 run B - only the signalised left turn (routes_left_turn.xml), filmed live, one TM seed per run.
#   SEED=1 [ROUTE=routes_left_turn_short] bash v58_left_turn.sh  -> captures/v58_<route>_seed1/
#   AGENT=$DEMO_ROOT/leaderboard/lb_demo_agent.py TAG=demo_ ROUTE=routes_demo_clean SEED=1 bash v58_left_turn.sh   (full run, demo agent)
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../env.sh"; export PYTHON=$DEMO_PY
SEED=${SEED:-1}; OUT="$DEMO_ROOT/captures/v58_${ROUTE:-routes_left_turn}_${TAG:-}seed$SEED"; mkdir -p "$OUT"
python3 "$HERE/v58_leaderboard_film.py" --clip "$OUT/full.mp4" > "$OUT/film.txt" 2>&1 &
film=$!
cd "$CARLA_ROOT/Skills/leaderboard/run-leaderboard-evaluation" && source scripts/env.sh >/dev/null
ROUTES=$DEMO_ROOT/leaderboard/${ROUTE:-routes_left_turn}.xml TEAM_AGENT=${AGENT:-$LEADERBOARD_ROOT/leaderboard/autoagents/npc_agent.py} \
CHECKPOINT_ENDPOINT=$OUT/results.json DEBUG_CHALLENGE=0 \
  bash scripts/run_leaderboard.sh --timeout 900 --traffic-manager-seed "$SEED" > "$OUT/run.txt" 2>&1
wait $film
grep -E "│ (RouteCompletion|Collision|ScenarioTimeout|AgentBlocked)" "$OUT/run.txt" | tail -4
tail -3 "$OUT/film.txt"
