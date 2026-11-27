# Source this before running any take:   source env.sh
# Machine paths come from env.local.sh (git-ignored; copy env.local.example.sh to start).
DEMO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DEMO_ROOT
if [ -f "$DEMO_ROOT/env.local.sh" ]; then
  source "$DEMO_ROOT/env.local.sh"
else
  echo "env.sh: no $DEMO_ROOT/env.local.sh; copy env.local.example.sh and set your paths" >&2
fi
for v in CARLA_ROOT SCENARIO_RUNNER_ROOT LEADERBOARD_ROOT DEMO_PY IAI_PY; do
  [ -n "${!v}" ] || echo "env.sh: $v is not set" >&2
done
export CARLA_UE58_ROOT=${CARLA_UE58_ROOT:-$CARLA_ROOT}   # run-carla-ue58-server does not derive it
export CARLA_HOST=${CARLA_HOST:-127.0.0.1}
export CARLA_PORT=${CARLA_PORT:-2000}
export TM_PORT=${TM_PORT:-8000}                    # use 8010 if GenTools is holding 8000
export PYTHONPATH="$SCENARIO_RUNNER_ROOT:$LEADERBOARD_ROOT:$CARLA_ROOT/PythonAPI/carla${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONIOENCODING=utf-8
# 5.3 (Inverted AI): the key lives in the git-ignored .env at the CARLA root and is read by the
# invertedai-traffic skill (source $CARLA_ROOT/Skills/python-api/invertedai-traffic/scripts/env.sh).
# Never write it into a file here.
