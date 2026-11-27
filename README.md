# CARLA scenarios and traffic: demos, clips and talk script

Self-contained demo kit for CARLA 1.0 (UE 5.8, `ue58-dev`) on scenarios and traffic: Traffic
Manager vs Inverted AI, navigation agents, ScenarioRunner, Scenic and the Leaderboard. It was
made for the "Scenarios and traffic" block of the CARLA 1.0 team talk (2026-11), and is kept
so the takes can be re-run, re-filmed or reused in another talk. It contains:
- the speaker script ([script.md](script.md));
- one-command demos for each live take;
- backup clips at 1920x1080 and 20 fps, ready to use as inserts or if a live take fails;
- the outputs the script quotes (`captures/`);
- the two slides (`slides/`).

The clips and captures were produced against the ue58-dev source build
(server `1.0-1ad2c15c9`, Town10HD_Opt), on 2026-11-18.

## Before you record

```bash
# 0. once per machine: your paths (CARLA checkout, ScenarioRunner, Leaderboard, the two venvs)
cp env.local.example.sh env.local.sh && $EDITOR env.local.sh       # git-ignored
# 1. the environment (paths, ports, venvs); run the rest from $CARLA_ROOT
source env.sh && cd "$CARLA_ROOT"
# 2. a server (headless for the clips; add WINDOW=1 RES=1920x1080 for the live screen share)
source Skills/ue58/run-carla-ue58-server/scripts/env.sh
DETACH=1 bash Skills/ue58/run-carla-ue58-server/scripts/run_server.sh game Town10HD_Opt
# 3. only for 5.3: nothing to export. The Inverted AI key is in the git-ignored .env at the
#    CARLA root (invertedai-traffic skill, Step 0); check it once with
Skills/python-api/invertedai-traffic/scripts/check_env.sh --online
```

- **The takes need a Town10HD_Opt world in asynchronous mode.** Every demo script takes the
  synchronous clock itself, and gives it back and destroys its actors on exit (Ctrl+C is safe).
  ScenarioRunner (5.6) loads Town01_Opt and the Leaderboard (5.8) loads Town12, so reload Town10
  after those.
- **Live vs backup:** without `--clip`, a demo moves the server window's camera with the shot.
  With `--clip FILE`, it also writes the mp4. Same script, same seed, same result.
- **Port 8000** is the default Traffic Manager port. If GenTools is running it holds 8000: use
  `TM_PORT=8010` (and `--tm-port 8010`).

## Takes

| Take | Live prompt (Agentic CARLA) · skill | Reproducible command (in `demos/`) | Backup clip (`clips/`) |
|---|---|---|---|
| **V5.1** empty to full city | "Fill Town10 with traffic and pedestrians" · spawn-vehicles, spawn-walkers | `python3 v51_fill_city.py` | `V5.1_fill_city.mp4` (35 s, aerial dolly, 70 cars and 60 walkers) |
| **V5.2a** one car +30%, runs reds | "Make that red car go 30% faster and run the red lights" · control-traffic | `python3 v52a_tm_tuning.py [--view chase]` | `V5.2a_tm_tuning_overview.mp4`, `..._chase.mp4` (25 s) |
| **V5.2b** bus and truck turning | (direct) | `python3 v52b_bus_turn.py` | `V5.2b_bus_turn_top.mp4` (18 s; prints the lane-centre offset) |
| **V5.3a** Inverted AI | (clips only; prompt shown as text) "Fill Town10 with realistic traffic using Inverted AI" · invertedai-traffic (`iai_client.py run -n 30 --hold`) | `"$IAI_PY" demos/v53_iai_behaviors.py flow --steps 900 --seed 5 --record $PWD/captures/v53_iai_flow/flow.log`, then `iai_windows.py` to pick the moments and `bash demos/v53a_film.sh` to film and join them | `V5.3a_iai_flow.mp4` (20 s, re-filmed 2026-11-26 with the map's parked cars hidden): three 7 s moments from three high cameras (the curved north road, the west avenue, a busy junction), chosen where about 70% of the cars on screen are moving; 39 cars, lights on. Old clips in `clips/old/v53a_2026-11-20/` and `clips/old/v53a_2026-11-26/` (with parked cars). **No live run on the call**: live it runs about 4x slower than real time |
| **V5.3d** TM vs Inverted AI, same start | | `STEPS=900 bash demos/v53d_same_start.sh`, then `python3 iai_windows.py ../captures/v53d/iai.csv ../captures/v53d/tm.csv --cam=... --length 20` and `FILM_ONLY=1 CAM=-107,-53,80,-82,-28,0 FOV=60 START=1 FILM_SECS=20 bash demos/v53d_same_start.sh` (camera panned 8 m left on 2026-11-26 so the cars stopped at the bottom-left crossing are in frame; previous framing `CAM=-115,-45,80,-90,-20,0` in `clips/old/v53d_2026-11-26b/`) | `V5.3d_tm_vs_iai_same_start.mp4` (20 s, 2026-11-25, re-filmed 2026-11-26 with the parked cars hidden): one INITIALIZE, the same 24 cars driven once by the TM and once by Inverted AI, filmed from above the plaza south-west of the central junction, the window where both sides are moving most (59%). On the TM side 7 of 24 cars stop for good after 30 s, so later windows show a stuck queue. Old 38 s version in `clips/old/v53d_2026-11-24/`, the version with parked cars in `clips/old/v53d_2026-11-26/` |
| **V5.3e** Inverted AI, dense junction | | `bash demos/v53_iai_behaviors.sh` (`MODES=dense`), then `replay_capture.py --view junction` | `V5.3e_iai_dense_junction.mp4` (30 s, angled), `V5.3e_iai_dense_top.mp4` (30 s, from above): 60 cars around the central junction, queues on every approach, gap acceptance and turns. Recorded 2026-11-24 (seed 11). The `stall` mode was tried twice and dropped: the one car that reached the broken-down car waited behind it, like the TM would |
| **V5.3c** co-simulation loop | | | `slides/deck2025_iai_cosim-16.png`, `-17.png` (slide 17 matches the current code) |
| **V5.4** navigation agent: "take the ego to the port" | 1) "Put thirty cars driving around Town10" · spawn-vehicles (`--hold`); 2) "Spawn a new ego on the north side of town, put a chase camera on it and show me its view" · spawn-vehicles `ego`, create-sensor, read-sensor `show`; 3) "Take the ego to the port" · navigate-to (`go --to=-105,70,0.5 --agent behavior`) | `bash v54_live.sh` (the three steps live, with the same skill scripts; cleans up on Ctrl+C or arrival) · `python3 v54_navigate_port.py [--view high]` for the clip | `V5.4_navigate_port_chase.mp4`, `..._high.mp4` (44 s, sped up in editing) |
| **V5.5** which tool | | | `slides/V5.5_which_tool.png` (reordered, with the navigation agents row; source `which_tool.html`) |
| **V5.6** ScenarioRunner, six scenarios | (clips only; prompts shown as text) "Run the DynamicObjectCrossing scenario", "summarize the results" · run-scenario, analyze-scenario-results | `bash demos/v56_record.sh <name>...`, then `python3 demos/sr_chain.py` | `V5.6_scenario_runner_chain.mp4` (55 s, 2026-11-26): FollowLeadingVehicle, DynamicObjectCrossing, OppositeVehicleRunningRedLight_4 (Town04), SignalizedJunctionLeftTurn (all SUCCESS), VehicleTurningRight_1 (Town01, FAILURE, clips the cyclist) and VehicleOpensDoorTwoWays (FAILURE, clips the open door), each labelled with name and verdict. Sources in `clips/src/` and `V5.6_object_crossing.mp4`; old FollowLeadingVehicle clip (placeholder textures) in `clips/old/v56_2026-11-18/`; the first 61 s six-scenario cut in `clips/old/v56_2026-11-26/` (OppositeVehicleRunningRedLight_1 and StaticCutIn replaced after the rehearsal: the ambulance crosses while the ego is already turning, and the cut-in happens beside the ego, not in front. Of the red-light variants only _4 shows the ambulance crossing right in front of the waiting ego; _2 never shows it, _3 and _5 cross to the side) |
| **V5.7** Scenic, 20 runs | (pre-recorded; prompt shown as text) "Run the merge-from-right scenario twenty times" · run-scenic-scenario | see below | `V5.7_scenic_grid.mp4` (60 s, 2x2, 2026-11-25): tile k plays runs k, k+4, k+8, k+12, k+16 back to back, each labelled "run N"; run 3 (bottom left, first) is the one where the car merges behind the ego. Sources: `V5.7_scenic_seed1-4.mp4` and `captures/v57_scenic/seedN/seedN.mp4`. Old 4-run grid in `clips/old/v57_2026-11-18/` |
| **V5.8** Leaderboard | "Explain this results.json to me" · read-leaderboard-results | see below (`v58_left_turn.sh` with `AGENT=` runs and films a route, `lb_labels.py` labels it) | `V5.8_leaderboard_route_8x.mp4` (55 s, 2026-11-26): one full run of `routes_demo_clean.xml` by the demo agent `leaderboard/lb_demo_agent.py`, 8x, scenarios labelled, collision marked, score card at the end; `V5.8_leaderboard_full.mp4` (399 s, real speed, labelled). Results: DS 56.21, RC 100%, penalty 0.562, 1 vehicle collision, 80% of traffic speed, no timeout (`captures/v58_routes_demo_clean_demo11_seed1/`). The plain npc_agent run (DS 27.97) and the two-run montage are in `clips/old/v58_2026-11-26b/`; older takes in `clips/old/v58_2026-11-19/`, `clips/old/v58_2026-11-26/` |
| **V5.9** collision, query, replay | "What collisions are in the recording?" · query-recording; "Replay it following the car that crashes" · replay-recording | `python3 v59_collision.py record` / `query` / `replay` | `V5.9a_collision_live.mp4` (16 s), `V5.9b_collision_replay_follow.mp4` (19 s, half speed) |

### V5.6: ScenarioRunner

DynamicObjectCrossing_1 runs on Town02_Opt (config in `scenario_runner/srunner/examples/ObjectCrossing.xml`).
With `--scenario`, ScenarioRunner takes no agent, so `v56_ego_driver.py` is a headless stand-in for
`manual_control.py -a`: it waits for the `hero`, puts it on autopilot and films it. Run the two side
by side, with the block 5 venv as `PYTHON` (the system python lacks `xmlschema`):

```bash
cd Skills/scenario-runner/run-scenario && export PYTHON=$DEMO_PY && source scripts/env.sh
OUTPUT=1 FILE=1 JSON=1 OUTPUT_DIR=$DEMO_ROOT/captures/v56_object_crossing RECORD=recordings TIMEOUT=300 \
  bash scripts/run_scenario.sh DynamicObjectCrossing_1 &
python3 $DEMO_ROOT/demos/v56_ego_driver.py --wait 400 [--clip $DEMO_ROOT/clips/V5.6_object_crossing.mp4]
$DEMO_PY ../analyze-scenario-results/scripts/analyze_results.py summary $DEMO_ROOT/captures/v56_object_crossing/*.json
```

Result recorded here (2026-11-25): **SUCCESS**, with 0 collisions and 11.9 s of the 60 s limit
(`captures/v56_object_crossing/`). The Traffic Manager autopilot stops for the pedestrian.

**The scenario chain (2026-11-26).** `demos/v56_record.sh` runs the recipe above for each name
(criteria in `captures/v56_<name>/`, clip in `clips/src/V5.6_<name>.mp4`), and `demos/sr_chain.py`
trims, labels and cross-fades them (edit its `SEGMENTS` table to change the cut; OppositeVehicleRunningRedLight_1 and StaticCutIn are recorded but commented out there):

```bash
bash demos/v56_record.sh FollowLeadingVehicle_1 OppositeVehicleRunningRedLight_4 SignalizedJunctionLeftTurn_1 \
  VehicleTurningRight_1 VehicleOpensDoorTwoWays_1   # the script stops at the first FAILURE: pass the rest again
python3 demos/sr_chain.py          # -> clips/V5.6_scenario_runner_chain.mp4
```

`OppositeVehicleRunningRedLight_1` exists twice (Town03_Opt and Town10HD_Opt), and ScenarioRunner runs
both; the ego driver only drives the first (Town03), so the second times out. Use the first result.
The 2026-11-18 FollowLeadingVehicle clip had grey placeholder textures (Town01 not streamed yet);
the re-recording is clean. Exit code 1 from the script just means one scenario FAILED.

### V5.7: Scenic

`scenic/merge_from_right.scenic` was generated from `merge_from_right.json` with
`create-scenic-scenario`, then the merge itself was added by hand (the generated file only placed
the car in the right lane). It uses `model srunner.scenic.models.model`, because Scenic 3.1.1's
own CARLA model has no blueprint table for client 1.0 (see "Known issues").

```bash
cd Skills/scenic/run-scenic-scenario && source scripts/env.sh
# live: render 1 opens Scenic's own pygame view; TIMEOUT covers the Town10 reload (~55 s)
COUNT=4 TIME=500 SEED=1 TIMEOUT=240 bash scripts/run_scenic.sh $DEMO_ROOT/scenic/merge_from_right.scenic
# backup clips: one recorded run per seed, then replayed with a chase camera
for s in 1 2 3 4; do COUNT=1 TIME=500 SEED=$s TIMEOUT=240 PARAMS="render 0" PARAMS2="record $DEMO_ROOT/captures/v57_scenic/seed$s" \
  bash scripts/run_scenic.sh $DEMO_ROOT/scenic/merge_from_right.scenic; done
cd $DEMO_ROOT/demos && for s in 1 2 3 4; do python3 replay_capture.py --log $DEMO_ROOT/captures/v57_scenic/seed$s/scenario1.log \
  --follow-type vehicle.lincoln.mkz --seconds 12 --clip $DEMO_ROOT/clips/V5.7_scenic_seed$s.mp4; done
```

Seeds 5 to 20 were recorded the same way on 2026-11-25 (`for s in $(seq 5 20)`, with
`export PYTHON=$DEMO_PY` before sourcing the skill's `env.sh`, or it finds no `scenic` CLI) and filmed
to `captures/v57_scenic/seedN/seedN.mp4`. The grid is one ffmpeg call: each input scaled to
960x540 with a `drawtext` "run N" label, `concat` five per tile, `xstack` the four tiles.

All twenty seeds ended on the scenario's own termination condition (the ego 70 m from its spawn).
In seed 3 the ego overtakes before the merge, so the car merges behind it. That's a good line
for the script.

### V5.8: Leaderboard

`leaderboard/routes_demo.xml` is the first 1.3 km of `routes_devtest.xml` route 0 (Town12), with
its first five scenarios. The full route is 7 km and 68 scenarios, which is too long for a
sped-up clip. The agent is the Leaderboard's own `npc_agent.py` (BasicAgent along the route).

```bash
cd Skills/leaderboard/run-leaderboard-evaluation && source scripts/env.sh
ROUTES=$DEMO_ROOT/leaderboard/routes_demo.xml TEAM_AGENT=$LEADERBOARD_ROOT/leaderboard/autoagents/npc_agent.py \
CHECKPOINT_ENDPOINT=$DEMO_ROOT/captures/v58_leaderboard/results.json RECORD_PATH=$DEMO_ROOT/captures/v58_leaderboard/rec \
  bash scripts/run_leaderboard.sh --debug 1 --timeout 600
```

Pass the route with `ROUTES=` rather than `--routes`. The wrapper's banner always prints its
default route file, although the evaluator does use the last `--routes` it receives.

Result (`captures/v58_leaderboard/`): **route completion 100%, infraction penalty 0.222, driving
score 22.19**. The infractions were four vehicle collisions (two of them into the Accident
scenario's police car), two min-speed infractions (70.8% of the surrounding traffic's speed), one
scenario timeout, and 24.7 m outside the route lanes. 1.55 km and 595 s of game time took
31 min of wall clock, the first Town12 load included. The recording is in `rec/` (200 MB).

**Filming it.** Replaying the Town12 recording into a camera does not work on this build: at 8x the
server crashed (SIGSEGV in Lumen; report under `Unreal/CarlaUnreal/Saved/Crashes/crashinfo-CarlaUnreal-pid-3001441-*`),
at 4x the replay's map load timed out, and at 1x the replay recreated only the hero, not the
scenario actors. So the clips are filmed from the evaluation itself: `v58_leaderboard_film.py`
waits for the `hero`, attaches a chase camera and writes one frame per Leaderboard tick (it never
ticks and never moves the spectator), plus every ego collision with its video time.

```bash
source $DEMO_ROOT/env.sh; export PYTHON=$DEMO_PY      # the wrapper needs the demo venv (py_trees, dictor, tabulate)
python3 $DEMO_ROOT/demos/v58_leaderboard_film.py --clip $DEMO_ROOT/clips/V5.8_leaderboard_full.mp4 &
cd Skills/leaderboard/run-leaderboard-evaluation && source scripts/env.sh
ROUTES=$DEMO_ROOT/leaderboard/routes_demo.xml TEAM_AGENT=$LEADERBOARD_ROOT/leaderboard/autoagents/npc_agent.py \
CHECKPOINT_ENDPOINT=$DEMO_ROOT/captures/v58_leaderboard_film/results.json DEBUG_CHALLENGE=0 \
  bash scripts/run_leaderboard.sh --timeout 900
```

The filmed run (2026-11-19) scored the same as the first one to two decimals: DS 22.19
(22.186 vs 22.194), RC 100%, penalty 0.222, the same four collisions. Small differences: 71.3% of
the traffic's speed (was 70.8%) and 26.5 m outside the lanes (was 24.7 m). It took about 40 min of wall clock on a freshly started server (Town12 loaded in about 3 min).
The police car hits are at 350–363 s of video (`captures/v58_leaderboard_film/collisions_video_time.txt`).

## Folder

```
script.md          speaker script (near-verbatim, with timings and fact sources)
env.sh             ports, PYTHONPATH; sources env.local.sh (machine paths, git-ignored;
                   template env.local.example.sh)
demos/             one script per take; common.py (clock, TM, cleanup, ffmpeg capture),
                   views.py (shared camera poses), replay_capture.py (film any recorder log)
clips/             backup clips, 1920x1080, 20 fps, h264
captures/          criteria tables, recorder queries, Scenic and Leaderboard runs
scenic/            merge_from_right.scenic and its spec
leaderboard/       routes (demo, clean, left/right turn) and lb_demo_agent.py
slides/            V5.5_which_tool.png (+ html), 2025-deck Inverted AI slides
talk/              the whole team talk: draft HTML and the "CARLA Behavior Modules" deck
```

`clips/` and `captures/` are git-ignored (about 8 GB); copy them alongside if you move the repo.

## Installed on the original machine (outside the repo)

What `env.local.sh` points at; set up the same on a new machine.

| What | Where | Notes |
|---|---|---|
| ScenarioRunner `ue58-dev` @ 8ef0906 | `/home/adas/CARLA/scenario_runner` | recorded as `SCENARIO_RUNNER_ROOT` in the Agentic CARLA config |
| Leaderboard `ue58-dev` @ 8ee0dcb | `/home/adas/CARLA/leaderboard` | recorded as `LEADERBOARD_ROOT`; detected as 2.1 scoring (additive penalty) |
| venv `block5` (`DEMO_PY`) | `/home/adas/CARLA/venvs/block5` | py-trees 2.6.0, Scenic 3.1.1, the Leaderboard requirements, numpy 2 |
| venv `block5-iai` (`IAI_PY`) | `/home/adas/CARLA/venvs/block5-iai` | `invertedai` at the commit pinned in `PythonAPI/examples/requirements.txt` (numpy 1.26); the skill uses it through `IAI_VENV` in the repo `.env` |

## Known issues found while preparing

- **Inverted AI drives through the map's parked cars.** Inverted AI knows only the OpenDRIVE roads
  and its own agents, so on Town10HD_Opt its cars pass through the 47 parked cars (`Car`
  environment objects); on screen they look like ghosts. `replay_capture.py --no-parked` hides them
  while filming (`enable_environment_objects(ids, False)`, restored afterwards); `v53a_film.sh` and
  `v53d_same_start.sh` pass it by default. `unload_map_layer(MapLayer.ParkedVehicles)` does not hide
  them on 1.0. The recordings stay valid: nothing Inverted AI saw changes. Worth a note in the
  invertedai-traffic skill.

- **Scenic 3.1.1 has no blueprint table for CARLA client 1.0** (it has 0.9.14–0.10.0), so
  `install-scenic verify` fails and `model scenic.simulators.carla.model` scenarios cannot
  resolve their vehicle categories. ScenarioRunner's `srunner.scenic.models.model` works, and
  that's what `merge_from_right.scenic` uses. This may be worth an issue or a skill note.
- **Scenic always reloads the map**, even when it's already loaded. Town10 takes about 55 s
  here, so `TIMEOUT=240`.
- **Inverted AI is slow-motion live.** The skill's client takes about 0.4 s of wall time per 0.1 s
  step, so the live take looks about 4x slow; the clips are replays of a recorded run, at real speed.
- **ScenarioRunner `--scenario` takes no agent.** The ego needs a separate driver
  (`v56_ego_driver.py` or `manual_control.py -a`).


**Re-run without the Accident (2026-11-25).** The 8x clip now uses `leaderboard/routes_demo_clean.xml`,
which is `routes_demo.xml` without `Accident_1` (the police-car crash). The reference agent still
collides three times, because it does not yield: it rubs the parked Mini pulling out, turns into a
crossing Charger at the signalised left turn, and is rear-ended by a taxi at the unsignalised right
turn. DS 27.97, RC 100%, penalty 0.280. `v58_leaderboard_film.py` now also writes `<clip>.track.csv`
(the hero's x, y per video frame), and `lb_labels.py` uses it to burn the scenario names in:

```bash
source $DEMO_ROOT/env.sh; export PYTHON=$DEMO_PY
python3 $DEMO_ROOT/demos/v58_leaderboard_film.py --clip $DEMO_ROOT/captures/v58_leaderboard_clean/full.mp4 &
cd Skills/leaderboard/run-leaderboard-evaluation && source scripts/env.sh
ROUTES=$DEMO_ROOT/leaderboard/routes_demo_clean.xml TEAM_AGENT=$LEADERBOARD_ROOT/leaderboard/autoagents/npc_agent.py \
CHECKPOINT_ENDPOINT=$DEMO_ROOT/captures/v58_leaderboard_clean/results.json DEBUG_CHALLENGE=0 \
  bash scripts/run_leaderboard.sh --timeout 900
cd $DEMO_ROOT/demos && python3 lb_labels.py --route ../leaderboard/routes_demo_clean.xml \
  --clip ../captures/v58_leaderboard_clean/full.mp4 --out ../clips/V5.8_leaderboard_full.mp4 \
  --fast 8 --fast-out ../clips/old/v58_2026-11-26/V5.8_leaderboard_route_8x.mp4
```

**One clean-ish full run with a demo agent (2026-11-26, the clip in use).** After the rehearsal the
montage was judged unclear, so the goal became one complete run. The plain `npc_agent.py`
(BasicAgent) only brakes for cars already on its path, so it drives into crossing traffic.
`leaderboard/lb_demo_agent.py` is that agent plus three rules:

- **Shoulder check:** in its first 15 m it waits while a moving car is beside it or up to 15 m
  behind it. The parking exit hit was a background car passing alongside as the ego pulled out.
- **Side guard:** it brakes when a car alongside, or up to 20 m behind, drifts into its lane.
  About 40 m before the signalised left turn a background car cuts in at the same spot in every
  run.
- **Junction yield:** near junctions it extrapolates moving cars 3 s ahead and brakes if one
  reaches its next 15 m of route before it clears it. Cars travelling along the route at that
  point count as lead cars and are ignored. After 20 s standing still it accepts gaps of 0.8 s and
  overrides BasicAgent's own junction check until it is through, but never with a car within 12 m
  ahead in its lane. The flow at the unsignalised right turn leaves 1.8–3.6 s gaps, so a strictly
  safe gap never comes.

It is a demo baseline. Like npc_agent it reads the dense route and the world, so it is not a
valid submission. `LB_DEMO_LOG=<file>` logs why it brakes, once a second.

```bash
AGENT=$DEMO_ROOT/leaderboard/lb_demo_agent.py TAG=demo11_ ROUTE=routes_demo_clean SEED=1 bash demos/v58_left_turn.sh
cd demos && python3 lb_labels.py --route ../leaderboard/routes_demo_clean.xml \
  --clip ../captures/v58_routes_demo_clean_demo11_seed1/full.mp4 --out ../clips/V5.8_leaderboard_full.mp4 \
  --fast 8 --fast-out ../captures/v58_routes_demo_clean_demo11_seed1/route_8x_labels.mp4
# then the 8x tag, the red collision note (40.3-44.5 s) and the 5 s score card are drawn with ffmpeg
# drawtext (use expansion=none for text with %).
```

Attempts (all `captures/v58_routes_*_demo*_seed1/`, about 18 min each with Town12 loaded):

| Attempt | DS | What went wrong |
|---|---|---|
| plain npc_agent | 28 | 3 collisions and a scenario timeout |
| demo1 | 47 | parking-exit hit; 236 s stuck at the right turn |
| demo2 | 66 | 0 collisions, but still stuck at the right turn (lead-car filter missing) |
| demo3–8 | (right turn alone) | fixing the gap acceptance; demo8 DS 100 |
| demo9 | 55 | cut in by a background car before the left turn |
| demo10 | (left turn alone) | side guard too late at 10 m |
| **demo11** | **56** | **1 collision: the flow car behind after the tight merge** |

**Montage of two runs (2026-11-26, superseded).** In run A the agent turns into the crossing Charger at the
signalised left turn (119 s); both cars then stand still for about 250 s until the scenario times
out (`ScenarioTimeoutTest` FAILURE). Run B is that turn alone (`leaderboard/routes_left_turn.xml`,
250 m before to 150 m after), filmed the same way. Seeds 1 and 2 both get brushed by a Mini in the
next lane about 40 m before the junction (the TM seed barely matters: the Leaderboard's scenario RNG
is fixed at 2000), and a shorter route (`routes_left_turn_short.xml`) collided twice; seed 1 takes
the turn itself cleanly, so the montage uses it, labelled as such.

```bash
SEED=1 bash demos/v58_left_turn.sh          # -> captures/v58_routes_left_turn_seed1/ (about 4 min with Town12 loaded)
python3 demos/lb_montage.py --run-b captures/v58_routes_left_turn_seed1/full.mp4 --b-start 40 --b-len 24 \
  --b-verdict 'run B: takes the turn cleanly (a car in the next lane brushed it just before)'
```
