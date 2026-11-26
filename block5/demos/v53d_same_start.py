"""V5.3d - Traffic Manager vs Inverted AI from the SAME starting positions.

One Inverted AI INITIALIZE gives N cars (pose, speed, blueprint, colour). The same
cars are then driven twice from that identical start, each run recorded:

  run A  Inverted AI  - large_drive every 0.1 s, actors teleported (the skill's loop)
  run B  Traffic Manager - same actors, same poses, same initial speeds, autopilot

Both runs use the same 0.1 s synchronous step and start with the traffic lights
reset, so the only difference is who drives. Film both logs with replay_capture.py
from the same view (v53d_same_start.sh does all of it).

Run with the IAI venv ($IAI_PY), key from the repo .env via the skill's env.sh:
  "$IAI_PY" v53d_same_start.py --out ../captures/v53d -n 30 --seed 7 --steps 400
"""
import argparse
import csv
import json
import math
import os
import random
import signal
import sys
import time

import carla

SKILL = os.path.join(os.environ.get('CARLA_ROOT', '/home/adas/CARLA/carla'),
                     'Skills/python-api/invertedai-traffic/scripts')
sys.path.insert(0, SKILL)
import iai_client as ic  # noqa: E402  (load_iai, LightSync, to_carla, location_of)

ROLE = 'cmp_npc'
STOP = {'flag': False}


def car_bps(world):
    return sorted([b for b in world.get_blueprint_library().filter('vehicle.*')
                   if b.has_attribute('base_type') and b.get_attribute('base_type').as_str() == 'car'],
                  key=lambda b: b.id)


def spawn(world, agents, physics):
    """Spawn each agent's blueprint/colour at its pose; returns {index: actor}."""
    lib = world.get_blueprint_library()
    out = {}
    for i, ag in enumerate(agents):
        bp = lib.find(ag['bp'])
        bp.set_attribute('role_name', ROLE)
        if ag['color'] and bp.has_attribute('color'):
            bp.set_attribute('color', ag['color'])
        loc = carla.Location(ag['x'], ag['y'], ag['z'])
        a = world.try_spawn_actor(bp, carla.Transform(loc, carla.Rotation(yaw=ag['yaw'])))
        if a is None:
            continue
        a.set_simulate_physics(physics)
        out[i] = a
    return out


def destroy(client, actors):
    client.apply_batch_sync([carla.command.DestroyActor(a.id) for a in actors], False)


def reset_lights(world):
    world.reset_all_traffic_lights()
    for tl in world.get_actors().filter('traffic.traffic_light*'):
        tl.freeze(False)


def run_iai(iai, client, world, a, resp, agents, keep, log):
    cmap = world.get_map()
    reset_lights(world)
    actors = spawn(world, agents, physics=False)
    if set(actors) != set(keep):
        print('[iai] WARN spawned %d of %d kept agents' % (len(actors), len(keep)))
    idx = [i for i in keep if i in actors]
    states = [resp.agent_states[i] for i in idx]
    props = [resp.agent_properties[i] for i in idx]
    recur = [resp.recurrent_states[i] for i in idx]
    for i, pr in zip(idx, props):
        ext = actors[i].bounding_box.extent
        pr.length, pr.width, pr.rear_axis_offset = 2 * ext.x, 2 * ext.y, 2 * ext.x / 3
    loc = ic.location_of(world, None)
    sync = ic.LightSync(world, loc, iai, 'carla')   # CARLA cycles the lights, IAI reads them
    world.tick()
    client.start_recorder(log)
    print('[iai] recording %d cars to %s' % (len(idx), log))
    t_api = 0.0
    fcsv = open(os.path.splitext(log)[0] + '.csv', 'w', newline='')
    wr = csv.writer(fcsv)
    wr.writerow(['step', 't', 'id', 'x', 'y', 'yaw_deg', 'speed'])
    try:
        for n in range(a.steps):
            if STOP['flag']:
                break
            world.tick()
            t0 = time.time()
            r = iai.large_drive(location=loc, agent_states=states, agent_properties=props,
                                recurrent_states=recur, traffic_lights_states=sync.from_carla(),
                                single_call_agent_limit=100, api_model_version='nBu1', random_seed=a.seed)
            t_api += time.time() - t0
            states, recur = r.agent_states, r.recurrent_states
            client.apply_batch([carla.command.ApplyTransform(actors[i].id, ic.to_carla(st, cmap))
                                for i, st in zip(idx, states)])
            for i, st in zip(idx, states):
                wr.writerow([n, round(n * 0.1, 1), i, round(st.center.x, 2), round(st.center.y, 2),
                             round(math.degrees(st.orientation), 1), round(st.speed, 2)])
            if (n + 1) % 50 == 0:
                print('[iai] step %d/%d, mean %.1f km/h, %.0f ms/step' % (
                    n + 1, a.steps, 3.6 * sum(s.speed for s in states) / len(states), 1000 * t_api / (n + 1)))
    finally:
        fcsv.close()
        client.stop_recorder()
        destroy(client, actors.values())
        world.tick()


def run_tm(client, world, a, agents, keep, log):
    tm = client.get_trafficmanager(a.tm_port)
    tm.set_synchronous_mode(True)
    tm.set_random_device_seed(a.seed)
    reset_lights(world)
    actors = spawn(world, agents, physics=True)
    if set(actors) != set(keep):
        print('[tm] WARN spawned %d of %d kept agents' % (len(actors), len(keep)))
    for i, v in actors.items():
        ag = agents[i]
        yaw = math.radians(ag['yaw'])
        v.set_target_velocity(carla.Vector3D(ag['speed'] * math.cos(yaw), ag['speed'] * math.sin(yaw), 0))
        v.set_autopilot(True, a.tm_port)
    world.tick()
    client.start_recorder(log)
    print('[tm] recording %d cars to %s' % (len(actors), log))
    fcsv = open(os.path.splitext(log)[0] + '.csv', 'w', newline='')
    wr = csv.writer(fcsv)
    wr.writerow(['step', 't', 'id', 'x', 'y', 'yaw_deg', 'speed'])
    try:
        for n in range(a.steps):
            if STOP['flag']:
                break
            world.tick()
            for i, v in actors.items():
                tf = v.get_transform()
                wr.writerow([n, round(n * 0.1, 1), i, round(tf.location.x, 2), round(tf.location.y, 2),
                             round(tf.rotation.yaw, 1), round(v.get_velocity().length(), 2)])
            if (n + 1) % 50 == 0:
                sp = [v.get_velocity().length() for v in actors.values()]
                print('[tm] step %d/%d, mean %.1f km/h' % (n + 1, a.steps, 3.6 * sum(sp) / len(sp)))
    finally:
        fcsv.close()
        client.stop_recorder()
        for v in actors.values():
            v.set_autopilot(False, a.tm_port)
        destroy(client, actors.values())
        world.tick()
        tm.set_synchronous_mode(False)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--host', default=os.environ.get('CARLA_HOST', '127.0.0.1'))
    p.add_argument('--port', type=int, default=int(os.environ.get('CARLA_PORT', 2000)))
    p.add_argument('--tm-port', type=int, default=int(os.environ.get('TM_PORT', 8000)))
    p.add_argument('--out', required=True, help='directory for start.json and the two .log files')
    p.add_argument('-n', '--number', type=int, default=30)
    p.add_argument('--seed', type=int, default=7)
    p.add_argument('--steps', type=int, default=400, help='0.1 s steps per run (400 = 40 s)')
    p.add_argument('--center', type=float, nargs=2, default=(-50.0, 20.0))
    p.add_argument('--size', type=float, default=250.0)
    p.add_argument('--only', choices=('iai', 'tm'), help='run just one side (same seed gives the same start)')
    p.add_argument('--take-clock', action='store_true',
                   help='proceed even if the world is already synchronous (nobody else may be ticking)')
    a = p.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    random.seed(a.seed)

    iai = ic.load_iai()
    client = carla.Client(a.host, a.port)
    client.set_timeout(60.0)
    world = client.get_world()
    s = world.get_settings()
    if s.synchronous_mode and not a.take_clock:
        sys.exit('world already synchronous: another client may own the clock (pass --take-clock if not)')
    left = [x for x in world.get_actors().filter('vehicle.*')]
    if left:
        sys.exit('%d vehicles already in the world; clear them first so both runs start alike' % len(left))
    s.synchronous_mode, s.fixed_delta_seconds = True, 0.1
    world.apply_settings(s)
    signal.signal(signal.SIGINT, lambda *_: STOP.update(flag=True))
    try:
        loc = ic.location_of(world, None)
        reset_lights(world)
        world.tick()
        lights = ic.LightSync(world, loc, iai, 'carla').from_carla()
        regions = iai.get_regions_default(location=loc, total_num_agents=a.number,
                                          area_shape=(a.size / 2, a.size / 2),
                                          map_center=tuple(a.center), random_seed=a.seed)
        t0 = time.time()
        resp = iai.large_initialize(location=loc, regions=regions,
                                    traffic_light_state_history=[lights] if lights else None,
                                    random_seed=a.seed)
        print('[init] %d agents in %.1f s (seed %d)' % (len(resp.agent_states), time.time() - t0, a.seed))

        cmap = world.get_map()
        bps = car_bps(world)
        agents = []
        for st, pr in zip(resp.agent_states, resp.agent_properties):
            if str(getattr(pr, 'agent_type', 'car')) not in ('car', 'AgentType.car'):
                agents.append(None)
                continue
            bp = random.choice(bps)
            color = random.choice(bp.get_attribute('color').recommended_values) if bp.has_attribute('color') else ''
            t = ic.to_carla(st, cmap, z_lift=0.3)
            agents.append({'x': t.location.x, 'y': t.location.y, 'z': t.location.z, 'yaw': t.rotation.yaw,
                           'speed': st.speed, 'bp': bp.id, 'color': color})
        # keep the agents that spawn together in an empty world (IAI places overlapping ones)
        probe = spawn(world, [ag or agents[0] for ag in agents], physics=False)
        keep = sorted(i for i in probe if agents[i] is not None)
        destroy(client, probe.values())
        world.tick()
        with open(os.path.join(out, 'start.json'), 'w') as f:
            json.dump({'seed': a.seed, 'center': a.center, 'size': a.size, 'keep': keep,
                       'agents': [agents[i] for i in keep]}, f, indent=1)
        print('[init] %d/%d cars spawn cleanly; start written to %s/start.json' % (len(keep), len(agents), out))

        if a.only in (None, 'iai'):
            run_iai(iai, client, world, a, resp, agents, keep, os.path.join(out, 'iai.log'))
        if a.only in (None, 'tm') and not STOP['flag']:
            run_tm(client, world, a, agents, keep, os.path.join(out, 'tm.log'))
    finally:
        s = world.get_settings()
        s.synchronous_mode, s.fixed_delta_seconds = False, None
        world.apply_settings(s)
        left = [x for x in world.get_actors().filter('vehicle.*') if x.attributes.get('role_name') == ROLE]
        destroy(client, left)
        print('[done] world asynchronous; %d leftovers swept' % len(left))


if __name__ == '__main__':
    main()
