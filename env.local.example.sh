# Machine-specific paths. Copy to env.local.sh (git-ignored) and edit; env.sh sources it.
export CARLA_ROOT=/path/to/carla                       # a ue58-dev checkout (Skills/, PythonAPI/, the server)
export SCENARIO_RUNNER_ROOT=/path/to/scenario_runner   # ue58-dev
export LEADERBOARD_ROOT=/path/to/leaderboard           # ue58-dev
# Two venvs, both with --system-site-packages so the carla wheel installed for the system python is visible:
#   DEMO_PY  ScenarioRunner, Scenic 3.1.1, Leaderboard requirements (numpy 2)
#   IAI_PY   invertedai (pins numpy 1.26, so it is kept apart)
export DEMO_PY=/path/to/venvs/demo/bin/python
export IAI_PY=/path/to/venvs/demo-iai/bin/python
