# Source this before running the block 5 takes:   source ZoomCall/block5/env.sh
# Paths are the ones on this machine; adjust if you run elsewhere.
B5="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export B5
export CARLA_ROOT=/home/adas/CARLA/carla
export CARLA_UE58_ROOT=$CARLA_ROOT                 # run-carla-ue58-server does not derive it
export SCENARIO_RUNNER_ROOT=/home/adas/CARLA/scenario_runner   # ue58-dev
export LEADERBOARD_ROOT=/home/adas/CARLA/leaderboard           # ue58-dev
export CARLA_HOST=${CARLA_HOST:-127.0.0.1}
export CARLA_PORT=${CARLA_PORT:-2000}
export TM_PORT=${TM_PORT:-8000}                    # use 8010 if GenTools is holding 8000
# Two venvs, both with --system-site-packages so the carla 1.0 wheel in ~/.local is visible:
#   block5      ScenarioRunner, Scenic 3.1.1, Leaderboard (numpy 2)
#   block5-iai  invertedai (pins numpy 1.26, so it is kept apart)
export B5_PY=/home/adas/CARLA/venvs/block5/bin/python
export IAI_PY=/home/adas/CARLA/venvs/block5-iai/bin/python
export PYTHONPATH="$SCENARIO_RUNNER_ROOT:$LEADERBOARD_ROOT:$CARLA_ROOT/PythonAPI/carla${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONIOENCODING=utf-8
# 5.3 (Inverted AI): the key lives in the git-ignored .env at the CARLA root and is read by the
# invertedai-traffic skill (source $CARLA_ROOT/Skills/python-api/invertedai-traffic/scripts/env.sh).
# Never write it into a file here.
