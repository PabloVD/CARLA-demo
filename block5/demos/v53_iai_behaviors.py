"""V5.3 extra - Inverted AI behaviours the Traffic Manager does not produce, staged and recorded.

Built on the invertedai-traffic skill's client (Skills/python-api/invertedai-traffic/
scripts/iai_client.py: key from .env, light mapping, spawning, clean-up). Run it with the
skill's interpreter:

  source Skills/python-api/invertedai-traffic/scripts/env.sh
  "$IAI_PY" v53_iai_behaviors.py stall     --record /abs/stall.log
  "$IAI_PY" v53_iai_behaviors.py dense     --record /abs/dense.log
  "$IAI_PY" v53_iai_behaviors.py lightsoff --record /abs/lightsoff.log

Modes
  stall      a broken-down car (hazard lights on) blocks the eastbound lane of Town10's north
             street (road 12, one lane each way). It is a CARLA-held agent: Inverted AI
             sees it every step but cannot move it, and the learned drivers have to deal
             with it (wait, change lane, squeeze past).
  dense      many cars in a small square around the central junction: gap acceptance,
             unprotected turns, merging.
  lightsoff  every traffic light switched off and frozen: the junction is negotiated
             with no signals at all.
  flow       45 cars spread over 200 m around downtown, for the V5.3a aerial clip.

Every step's agent states go to <record>.csv (step, t, actor id, x, y, yaw, speed), so the
interesting moments can be found afterwards and filmed from the recording with
replay_capture.py (recorded actor ids are kept by the replayer).
"""
import argparse
import csv
import math
import os
import random
import signal
import sys
import time

import carla

SKILL = os.path.join(os.environ.get('CARLA_ROOT', '/home/adas/CARLA/carla'),
                     'Skills', 'python-api', 'invertedai-traffic', 'scripts')
sys.path.insert(0, SKILL)
import iai_client as ic  # noqa: E402

STALL_AT = carla.Location(-5.0, 69.7, 0.0)   # Town10 road 12, the north street: ONE lane each way;
                                             # eastbound lane, 32 m before the next junction
PRESETS = {  # mode -> (cars, square side in m, centre)
    'stall': (40, 140.0, (-5.0, 60.0)),
    'dense': (70, 130.0, (-48.0, 20.0)),
    'lightsoff': (50, 150.0, (-48.0, 20.0)),
    'flow': (45, 200.0, (-48.0, 20.0)),   # spread out, for the V5.3a aerial: cars on the move
}

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('mode', choices=sorted(PRESETS))
p.add_argument('--host', default=os.environ.get('CARLA_HOST', '127.0.0.1'))
p.add_argument('--port', type=int, default=int(os.environ.get('CARLA_PORT', '2000')))
p.add_argument('--timeout', type=float, default=30.0)
p.add_argument('--location', default=None)
p.add_argument('-n', '--number', type=int)
p.add_argument('--size', type=float)
p.add_argument('--steps', type=int, default=450, help='0.1 s steps (450 = 45 s)')
p.add_argument('--seed', type=int, default=11)
p.add_argument('--record', required=True, help='CARLA recorder .log (absolute path); the CSV goes next to it')
p.add_argument('--api-model', default='nBu1')
a = p.parse_args()
n_cars, size, center = PRESETS[a.mode]
n_cars = a.number or n_cars
size = a.size or size

iai = ic.load_iai()
client, world = ic.connect(a)
cmap = world.get_map()
location = ic.location_of(world, a.location)
random.seed(a.seed)
stop = {'flag': False}
signal.signal(signal.SIGINT, lambda *_: stop.update(flag=True))

previous = world.get_settings()
s = world.get_settings()
s.synchronous_mode, s.fixed_delta_seconds = True, ic.STEP
world.apply_settings(s)
lights = list(world.get_actors().filter('traffic.traffic_light*'))
actors, stall_actor = [], None
from invertedai.common import AgentProperties, AgentState, Point, RecurrentState  # noqa: E402
try:
    if a.mode == 'lightsoff':
        for tl in lights:
            tl.set_state(carla.TrafficLightState.Off)
            tl.freeze(True)
    sync = ic.LightSync(world, location, iai, 'carla')   # CARLA cycles the lights, IAI reads them
    world.tick()
    tl0 = sync.from_carla()

    pre_states, pre_props = None, None
    if a.mode == 'stall':
        wp = cmap.get_waypoint(STALL_AT)
        if not cmap.name.endswith('Town10HD_Opt'):
            sys.exit('FAIL stall is placed for Town10HD_Opt; the server has %s loaded' % cmap.name)
        st = wp.transform
        pre_states = [AgentState(center=Point(x=st.location.x, y=st.location.y),
                                 orientation=math.radians(st.rotation.yaw), speed=0.0)]
        pre_props = [AgentProperties(length=4.9, width=2.1, rear_axis_offset=1.6, agent_type='car')]
        print('[beh] broken-down car at (%.1f, %.1f) road %d lane %d yaw %.0f'
              % (st.location.x, st.location.y, wp.road_id, wp.lane_id, st.rotation.yaw))

    regions = iai.get_regions_default(location=location, total_num_agents=n_cars,
                                      area_shape=(size / 2, size / 2), map_center=center,
                                      random_seed=a.seed)
    t0 = time.time()
    resp = iai.large_initialize(location=location, regions=regions,
                                agent_states=pre_states, agent_properties=pre_props,
                                traffic_light_state_history=[tl0] if tl0 else None,
                                random_seed=a.seed)
    print('[beh] %s: initialized %d agents in %.1f s' % (a.mode, len(resp.agent_states), time.time() - t0))
    states, props, recur = ic.spawn_npcs(world, resp, actors)
    print('[beh] spawned %d cars' % len(actors))

    stall_i = None
    if a.mode == 'stall':
        sx, sy = pre_states[0].center.x, pre_states[0].center.y
        stall_i = min(range(len(states)), key=lambda i: math.hypot(states[i].center.x - sx, states[i].center.y - sy))
        d = math.hypot(states[stall_i].center.x - sx, states[stall_i].center.y - sy)
        stall_actor = actors[stall_i]
        stall_state = AgentState(center=Point(x=sx, y=sy), orientation=pre_states[0].orientation, speed=0.0)
        stall_actor.set_light_state(carla.VehicleLightState(
            carla.VehicleLightState.LeftBlinker | carla.VehicleLightState.RightBlinker | carla.VehicleLightState.Position))
        print('[beh] broken-down car = actor %d (%s), %.1f m from the requested spot'
              % (stall_actor.id, stall_actor.type_id, d))

    client.start_recorder(a.record, True)
    out = open(os.path.splitext(a.record)[0] + '.csv', 'w', newline='')
    wr = csv.writer(out)
    wr.writerow(['step', 't', 'id', 'x', 'y', 'yaw_deg', 'speed', 'stalled'])
    for n in range(a.steps):
        if stop['flag']:
            break
        world.tick()
        resp = iai.large_drive(location=location, agent_states=states, agent_properties=props,
                               recurrent_states=recur, traffic_lights_states=sync.from_carla(),
                               single_call_agent_limit=100, api_model_version=a.api_model,
                               random_seed=a.seed)
        states, recur = list(resp.agent_states), list(resp.recurrent_states)
        if stall_i is not None:
            states[stall_i] = stall_state      # CARLA holds it: IAI sees it, cannot move it
        client.apply_batch([carla.command.ApplyTransform(x.id, ic.to_carla(st, cmap))
                            for x, st in zip(actors, states)])
        for x, st in zip(actors, states):
            wr.writerow([n, round(n * ic.STEP, 1), x.id, round(st.center.x, 2), round(st.center.y, 2),
                         round(math.degrees(st.orientation), 1), round(st.speed, 2), int(x is stall_actor)])
        if n % 100 == 0:
            print('[beh] step %d, mean speed %.1f km/h' % (n, 3.6 * sum(st.speed for st in states) / len(states)),
                  flush=True)
    out.close()
finally:
    try:
        client.stop_recorder()
    except RuntimeError:
        pass
    client.apply_batch_sync([carla.command.DestroyActor(x.id) for x in actors])
    if a.mode == 'lightsoff':
        for tl in lights:
            tl.freeze(False)
        world.reset_all_traffic_lights()
    world.apply_settings(previous)
    print('[beh] destroyed %d cars, world restored (synchronous=%s)' % (len(actors), previous.synchronous_mode))
