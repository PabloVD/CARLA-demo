# Block 5 · Scenarios and traffic: speaker script

Near-verbatim script for block 5 of the CARLA 1.0 team talk. **Scenarios dev** is you (Pablo).
The others are labelled by role, as in the draft: **Content dev** (block 4), **Agentic dev**
(block 2), **Sensors dev** (block 3) and **AV stacks dev** (block 6). Treat the wording as a
starting point and say it your own way. The facts, numbers and commands are the ones that have
been checked.

Target time: about 15 min. `[V5.x]` is the take on screen. Each take has a live command and a
backup clip in `clips/` (see `README.md`).

---

## Introduction: who I am (≈0:20)

> **Scenarios dev:** Hi, I'm Pablo, the machine learning scientist on the CARLA team. I work mostly on traffic simulation in CARLA, specially in data driven traffic, autonomous agents and other machine learning and computer vision tasks and tools.

---

## Handoff in from block 4 (≈0:15)

> **Content dev:** …so that's the catalogue: cars, trucks, buses, people. Now we've got a city
> full of things that don't move.
>
> **Scenarios dev:** Right, a beautiful city where nothing happens. Let me share my screen. This
> is the same Town10, completely empty.

> Now we will review the two ways we support in CARLA to simulate traffic: TrafficManager and InvertedAI. Next, the navigation agents to have baselines for our stacks. An then, the tools to simulate scenarios and verdict them. Lets start with the traffic.

## 5.1 Opening: from an empty city to a full one (≈1:00) · `[V5.1]`

**On screen:** Town10, empty. One prompt to the assistant.

> Lets bring some life into our Carla Town.
> Lets open our favourite AI assistant, in this case Claude Code, and lets start talking to them.

> **Prompt:** *"Fill Town10 with traffic and pedestrians."*  ·  skills: `spawn-vehicles`, `spawn-walkers`

> **Scenarios dev:** With this one sentence, tens of cars and pedestrians start moving. Now we are using the skill in CARLA to generate traffic.

## 5.2 Traffic Manager (≈2:00) · `[V5.2a]` `[V5.2b]`

> **Scenarios dev:** Everything you see moving is the Traffic Manager. It's the CARLA's built-in
> autopilot: it lives in the client, uses the simulator's ground truth and can easily scale to hundreds of
> vehicles.
> It's rule-based, everything is made with handmade rules.
> It follows lanes, keeps a distance, stops at lights, changes lanes. But it is very customizable. Every one of these rules is a knob, globally or per vehicle. Lets play with some of them. We can see here several blue cars. So lets modify their behavior.

> **Prompt:** *"Make all blue cars go 50% slower and run the red lights."*  ·  skill: `control-traffic`
> (`vehicle_percentage_speed_difference(car, 50)`, `ignore_lights_percentage(car, 100)`)

> **Scenarios dev:** The light's red, the black car stops… and ours just goes through. Note the
> minus: in the Traffic Manager, *minus* 50 means 50% *above* the limit. Classic trap.
>
> One of the most valuable points in the TrafficManager is that it's deterministic: synchronous mode plus a
> seed gives you the same traffic every run, collisions included.
>
> **Sensors dev:** It's very polite traffic, though. Everyone keeps exactly the same gap.
>
> **Scenarios dev:** That's the thing. It's all rules: fast, controllable and deterministic, but isd very predictable.
> Nobody hesitates, nobody squeezes in. What can we do to have a more realistic traffic simulation? For that, we need to learn directly from real drivers.

## 5.3 Inverted AI: learned traffic (≈2:00) · `[V5.3a]` `[V5.3c]` `[V5.3d]` `[V5.3e]`

> **Scenarios dev:** That's Inverted AI. Their models are trained on large amounts of real
> driving, filmed from drone data all over the world, from >30 countries, >1M miles. So the traffic is diverse and reactive:
> people hesitate at a junction, nudge in, negotiate. And it's really easy to plug in: an API
> key in a file that git ignores, and one sentence to the assistant. There's an
> `invertedai-traffic` skill for it.

**On screen:** clips only, no live run (live it runs about four times slower than real time).
Optionally show the prompt as text: *"Fill Town10 with realistic traffic using Inverted AI."*
·  skill: `invertedai-traffic`. Then `[V5.3a]`.
(If asked: the map's own parked cars are hidden in the Inverted AI clips. Inverted AI only knows
the road network and its own agents, so its cars would drive straight through them.)

> **Scenarios dev:** I'm showing a video here because the downside of InvertedAI is that it is slower than real time. And that's because every step is a round trip to their API. It's co-simulation, and the loop is simple. Every tick, CARLA sends the
> traffic-light states, Inverted AI's DRIVE API answers with where every car goes next, CARLA
> moves them and ticks the world. `[V5.3c]` CARLA still owns everything else: the world, the
> physics, your ego, the sensors, the pedestrians. So everything else in this call works on top
> unchanged: cameras, the recorder, your stack.
>

> So how is it different from the Traffic Manager? Here's a fair test: the very same cars, in
> the very same starting positions, driven twice. The Traffic Manager on the left, Inverted AI
> on the right. The only thing that changes is who's driving. `[V5.3d]`
>
> Within a few seconds they split.

> We can see some of the more natural and organic behavior in the right: some cars stop over the crosswalk, they present different velocities, do not align exactly with the lanes, have different gaps... Contrary to the trafficmanager simulation, whose traffic looks more organized.

>
> **AV stacks dev:** So I can test my stack against traffic that I didn't script myself.
>
> **Scenarios dev:** Exactly, and that's the point. Behaviour that wasn't written by the person
> running the test. That's the other way to fill the city, the more realistic one.
>
> **AV stacks dev:** That's everyone else. What about my car?

## 5.4 Navigation agents: driving one car (≈1:30) · `[V5.4]`

> **Scenarios dev:**  So we have two different ways to simulate the background traffic: the TrafficManager and InvertedAI. But in most of autonomous driving tests, there is a single vehicle which is more important that anyone else: the ego vehicle, which usually presents sensors and has to drive somewhere specific.

> For that, CARLA has navigation agents. A navigation agent drives one car, the ego, plans a route on the road map, follows it, and stops for lights and for whatever is in its way.

**On screen:** the server window with Traffic Manager traffic, and a second window with the ego's
chase camera, both live. (One command for the whole take: `bash demos/v54_live.sh`.)

> Lets come back to our previous simulation with TrafficManager.
>
> **Prompt:** *"Spawn a new ego on the north side of town, put a chase camera on top of it and show me its view. Take the ego to the port."*
> ·  skills: `spawn-vehicles` (`ego`), `create-sensor`, `read-sensor` (`show`), `navigate-to` (BehaviorAgent)

> **Scenarios dev:** So the Traffic Manager is driving everyone else, and this one is ours: a
> fresh ego with a camera on it, live in that window.
>
> **Prompt:** *"Take the ego to the port."*  ·  

> Here we are using the navigation agents. Three agents ship with CARLA. BasicAgent just gets there. BehaviorAgent has a character:
> cautious, normal or aggressive, which changes its top speed, how close it follows and whether
> it tailgates and overtakes. And ConstantVelocityAgent holds one speed whatever happens.

> Here the agent plans the route, follows it, respects the lights and gets through the Traffic Manager's cars.

>
> **AV stacks dev:** So it's a stand-in for my stack.
>
> **Scenarios dev:** These navigation agents can be used as baselines for our tests and autonomous driving stacks.

## 5.5 Which tool to use (≈0:45) · `[V5.5]` slide

> **Scenarios dev:** So, lets recap. We have two tools to fill the world: the Traffic Manager, by
> rules, and Inverted AI, learned. The navigation agents drive one car, your ego, for baselines.
> But to test something you need the same situation again and again, and a verdict at the end.

> For that we have three different tools, which build *specific* situations, from less to more structure: ScenarioRunner, Scenic and the
> Leaderboard. Lest review them one by one.
>

## 5.6 ScenarioRunner (≈2:00) · `[V5.6]`

> **Scenarios dev:** That's ScenarioRunner. It ships
> near to one hundred ready-made configurations: cut-ins, control loss, pedestrians crossing, junctions with and
> without lights. You write your own in Python, as behaviour trees (actions, triggers and pass/fail
> criteria), or you can use other standards in the autonomous driving community such as OpenSCENARIO 1, based on xml files, or OpenSCENARIO 2, which makes use of a declarative domain specific language DSL for defining the scenes.

**On screen:** clips only, no live run. `[V5.6]` six ready-made scenarios back to back
(`V5.6_scenario_runner_chain.mp4`, 61 s), each labelled with its name and verdict. The ego is
driven by the Traffic Manager autopilot. Optionally show the prompts as text: *"Run the
DynamicObjectCrossing scenario"* · skill: `run-scenario`, and *"Summarize the results"* · skill:
`analyze-scenario-results`.

1. **FollowLeadingVehicle** (0:00, Town01): the car ahead brakes; the ego keeps its distance. SUCCESS.
2. **DynamicObjectCrossing** (≈0:12, Town02): a pedestrian steps out from behind a phone box; the ego stops. SUCCESS.
3. **OppositeVehicleRunningRedLight** (≈0:22, Town03): an ambulance runs the red light across the junction. SUCCESS.
4. **SignalizedJunctionLeftTurn** (≈0:31, Town10): a left turn across oncoming traffic. SUCCESS.
5. **StaticCutIn** (≈0:41, Town10): a car pulls out of the stopped lane next to the ego. SUCCESS.
6. **VehicleOpensDoorTwoWays** (≈0:52, Town10): a parked car opens its door into the ego's lane; the ego swerves but clips the door. FAILURE: collision.

> **Scenarios dev:** Here are six of them, back to back: a car braking ahead, a pedestrian
> stepping out from behind a phone box, an ambulance running a red light, a left turn across
> traffic, a car cutting in, and a parked car opening its door. `[V5.6]` Each one ends in a verdict,
> pass/fail criteria like collisions and time limits. The first five pass. The last one fails:
> the ego swerves but still clips the open door, and the collision test catches it. Same configuration, same check,
> as many times as you want, against whatever is driving the ego.
>
> **Content dev:** And if I want a hundred slightly different versions of that, not the same one?

## 5.7 Scenic (≈1:45) · `[V5.7]`

> **Scenarios dev:** Then you want Scenic. Scenic is a probabilistic programming language used to model scenes and dynamic driving scenarios for autonomous vehicles and simulation environments. In Scenic you don't write *a* scene, you write the
> *rules* of a scene, and it samples them. Here's "a car merges in from the right": one file,
> about 60 lines. Where it happens on the map, how far ahead the other car starts, both speeds
> and when it decides to merge are all random within limits.
>
> There are different gaps, different timing. And this allow you to discover the cases you wouldn't have thought to write.

## 5.8 Leaderboard (≈1:30) · `[V5.8]`

> **Scenarios dev:** And when you want to score a whole driving agent, there's the Leaderboard.
> Long routes with scenarios placed along them, and three numbers: route completion, an
> infraction penalty, and the driving score that combines them. It's the open challenge, and the
> skills cover the whole loop: writing the agent, evaluating it locally, packaging it for
> submission and reading the results.

**On screen:** `[V5.8]` a montage of two Leaderboard runs on Town12 (`V5.8_leaderboard_montage.mp4`,
38 s, at 4x for the scenarios and 8x for the driving in between). Run A is the first 1.5 km of
devtest route 0 with four scenarios; run B is the signalised left turn alone, with other traffic.
Each scenario is named on screen as the car reaches it:

1. **Parking exit**, run A (0:00): the ego pulls out from between two parked cars and touches one.
2. **Left turn at a traffic light**, run A (≈0:07): it turns across oncoming traffic into a crossing
   car. Card (≈0:15): both cars then sat there for 4 minutes until the scenario timed out.
3. **The same left turn**, run B (≈0:18): this time it takes the turn cleanly (a car in the next
   lane brushed it just before the junction).
4. **Right turn, no traffic light**, run A (≈0:30): a right turn into crossing traffic; the car behind runs into it.
5. **Left turn, no traffic light**, run A (≈0:36): a left turn across traffic at an unsignalised junction.

> **Prompt:** *"Explain this results.json to me."*  ·  skill: `read-leaderboard-results`

> **Scenarios dev:** Here's our agent, the reference one that ships with the Leaderboard: the same
> BasicAgent from a few minutes ago, following the route. It finished the route: 100% route completion.
> But its driving score is only 28. Why? Three collisions. It touched a parked car pulling out,
> it turned left at the light straight into a crossing car instead of letting it go first (and
> then both sat there until the scenario timed out; in a second run, with other traffic, it
> takes that same turn cleanly), and
> in the right turn without a light the car behind ran into it. It also timed out one scenario
> and left its lanes for 21 m. The penalties add up (0.7 for each collision, 0.4 for the
> timeout, a little for driving slightly below the traffic's speed), about 2.5 here, and the
> multiplier is one over one plus that: 0.28. The driving score is completion times that:
> 100 × 0.28 ≈ 28.
>
> **AV stacks dev:** So getting to the end isn't the hard part.
>
> **Scenarios dev:** No. Getting there *cleanly* is. And that's the bar your stack is measured against.

## 5.9 Recorder and replayer (≈1:30) · `[V5.9]`

> **Scenarios dev:** Last piece, and it connects everything. Whatever you run (Traffic Manager,
> Inverted AI, a scenario), you can record it. Let's consider a scene where something went wrong: a taxi that ignored other cars, heading for a queue at a red light, leading to a collision, with the Lincoln at the back of the queue.

> **Scenarios dev:** `[V5.9b]` With the replayer, we can review the exact same situation, but placing new sensors. Here it is again, exactly as it happened, from behind the taxi,
> at half speed, with the same transforms. It also keeps the weather and the wheels' steering and spin. We can also query the recorder to see the collisions without even replaying it.

## Handoff out to block 6 (≈0:15)

> **Scenarios dev:** Just to recap, these are the different options that we support in CARLA to simulate scenarios: ScenarioRunner for building specific handcrafted scenarios, Scenic to allow randomized variations of a scene, and the Leaderboard, to test an agent in a full list of concatenated interesting driving situations.
> But a scenario is there to test *something*. And the really interesting thing to test is a full autonomous driving stack.
>
> **AV stacks dev:** Then let's swap that taxi for a car that Autoware is driving. I'll share.

---

### Timing

| Moment | Time |
|---|---|
| Introduction | 0:20 |
| Handoff in + 5.1 | 1:15 |
| 5.2 | 2:00 |
| 5.3 | 2:00 |
| 5.4 | 1:30 |
| 5.5 | 0:45 |
| 5.6 | 2:00 |
| 5.7 | 1:45 |
| 5.8 | 1:30 |
| 5.9 + handoff out | 1:45 |
| **Total** | **≈14:50** |

### Facts used, and where they were checked

| Claim | Source |
|---|---|
| 96 ScenarioRunner configs, ue58-dev | `install_scenario_runner.py verify`: "96 configs across 19 types" |
| OpenSCENARIO 1.x and 2.0 | ue58-dev ships `srunner/osc2`, `--openscenario2`, 16 `.xosc` |
| TM lateral control rebuilt for Chaos, buses and trucks hold their lane, wide turns | CHANGELOG, "Improved the Traffic Manager" |
| Bus ≤ 0.8 m and truck ≈ 1 m from the lane centre | `v52b_bus_turn.py` output (0.81 m and 1.04–1.15 m) |
| Deterministic, collisions included | `core_traffic_manager.md` (deterministic mode), `deterministic_collisions.py` |
| Three agents (Basic, Behavior, ConstantVelocity); Behavior profiles cautious/normal/aggressive set max speed, following distance, tailgating; route over the road graph (A*), PID controllers; client-side, one vehicle | `Docs/core_agents.md`; `agents/navigation/behavior_types.py`, `global_route_planner.py`, `controller.py` |
| Leaderboard reference agent is a BasicAgent | `leaderboard/autoagents/npc_agent.py` |
| Route ≈ 300 m in ≈ 41 s | `v54_navigate_port.py` output (296 m, arrived at 41.0 s) |
| Inverted AI loop: TL states → `large_drive` → transforms → tick | `invertedai-traffic/scripts/iai_client.py` (and `invertedai_traffic.py`); 2025 deck slide 17 matches |
| The skill: `large_initialize` places the cars, `large_drive` drives them, lights synced on Town10HD; ≈0.4 s wall per 0.1 s step (≈4x slower than real time); cars only; key read from the git-ignored `.env`, cleans up on exit | `Skills/python-api/invertedai-traffic/SKILL.md`, `scripts/iai_client.py`, `scripts/env.sh` |
| DynamicObjectCrossing_1 (Town02_Opt): 0 collisions, 11.9 s of 60 s, SUCCESS | `captures/v56_object_crossing/*.txt`, `summary.txt` |
| V5.6 chain, ego on TM autopilot (2026-11-26): FollowLeadingVehicle_1 (Town01) SUCCESS; OppositeVehicleRunningRedLight_1 (Town03) SUCCESS; SignalizedJunctionLeftTurn_1 SUCCESS, 15.9 s of 80 s; StaticCutIn_1 SUCCESS, 36.7 s of 60 s; VehicleOpensDoorTwoWays_1 FAILURE, 1 collision (the open door), all on Town10HD_Opt except where noted | `captures/v56_<name>/summary.txt`; clip built by `demos/sr_chain.py` |
| Leaderboard run B (signalised left turn alone, `routes_left_turn.xml`, TM seed 1): RC 100%, 1 collision (a Mini in the next lane, ≈40 m before the junction), no scenario timeout; the turn itself clean. Seeds 2 and a shorter route also collided; the TM seed barely changes the run (scenario RNG fixed at 2000 in `simulation_data.py`) | `captures/v58_routes_left_turn_seed{1,2}/`, `captures/v58_routes_left_turn_short_seed1/` |
| Inverted AI cars drive through the map's parked cars (Town10HD_Opt: 47 `Car` environment objects); hidden while filming with `enable_environment_objects(..., False)`; `unload_map_layer(ParkedVehicles)` does not hide them on 1.0 | checked 2026-11-26 with a camera; no IAI-IAI overlaps in `flow.csv`/`v53d/iai.csv` (900 steps) |
| Collision at t = 5 s, 15 s, 300 frames | `captures/v59_collisions.txt`, `v59_file_info.txt` |
| Recorder keeps weather and wheel steer/spin | CHANGELOG, "Extended the recorder and replayer"; `core_recorder.md` |
| Leaderboard: 100% route completion, penalty 0.280, driving score 27.97; 3 vehicle collisions (parking exit, signalised left turn, unsignalised right turn), 1 min-speed infraction (93.6% of traffic speed), 1 scenario timeout, 21.2 m outside lanes (1.38%); 1.55 km, 484 s game time | `captures/v58_leaderboard_clean/results.json` (read-leaderboard-results), route `leaderboard/routes_demo_clean.xml` (routes_demo.xml without Accident_1), filmed 2026-11-25 |
| Penalty is additive in LB 2.1: 1/(1 + Σ), collision 0.7, timeout 0.4, min speed 0.4 × (1 − %), outside lanes multiplies by (1 − %): 1/(1 + 3 × 0.7 + 0.4 + 0.4 × 0.064) × (1 − 0.0138) = 1/3.526 × 0.986 ≈ 0.280 | `leaderboard/utils/statistics_manager.py` (`PENALTY_VALUE_DICT`, `compute_route_statistics`) |
| Inverted AI trained on real driving filmed by drones around the world (no figure: the 2025 deck's "30+ countries, 1M+ miles" is not found in any current source, checked 2026-11-19) | W&B case study: "massive quantities of video data sourced from drone pilots flying all over the world" (wandb.ai/site/customers/making-simulations-more-human-with-inverted-ai); DRIVE/INITIALIZE/BLAME still in docs.inverted.ai SDK reference |
