"""V5.9 - Recorder and replayer: record a collision, query it, replay it following the car.

  record  A queue waits at a red light on the central Town10 junction; a taxi
          whose Traffic Manager ignores other vehicles rear-ends it. The run is
          recorded (with additional data) to captures/v59_collision.log.
  query   "what collisions are in the recording?"  -> show_recorder_collisions,
          plus the file header; both saved to captures/.
  replay  "replay it following the car that crashes" -> replay_file around the
          impact at half speed, chase camera on the replayed taxi.

Live equivalents: record-simulation (record.py start/stop),
query-recording (query.py collisions --type1 v --type2 v),
replay-recording (replay.py play --start <t> --follow <id> --time-factor 0.5).
"""
import json
import os
import re

import carla
from common import parser, Session, look_at, junction_of, FPS

HERE = os.path.dirname(os.path.abspath(__file__))
CAPS = os.path.abspath(os.path.join(HERE, '..', 'captures'))
LOG = os.path.join(CAPS, 'v59_collision.log')
META = os.path.join(CAPS, 'v59_collision.json')

p = parser(__doc__, seconds=20)
p.add_argument('cmd', choices=['record', 'query', 'replay'])
p.add_argument('--log', default=LOG, help='absolute path, on the server machine')
p.add_argument('--time-factor', type=float, default=0.5)
a = p.parse_args()
os.makedirs(CAPS, exist_ok=True)


def red_light_setup(s):
    tls = list(s.world.get_actors().filter('traffic.traffic_light'))
    red_tl = min(tls, key=lambda t: min(sw.transform.location.distance(carla.Location(-50, -8, 0))
                                        for sw in t.get_stop_waypoints()))
    stops = sorted(red_tl.get_stop_waypoints(), key=lambda sw: abs(sw.lane_id))
    for tl in red_tl.get_group_traffic_lights():
        tl.set_state(carla.TrafficLightState.Red if tl.id == red_tl.id else carla.TrafficLightState.Green)
        tl.freeze(True)
    return stops, junction_of(stops[0]).bounding_box.location


def record():
    s = Session(a)
    stops, center = red_light_setup(s)
    lane = stops[0]
    queue_cars = []
    for d, bp in ((3.0, 'vehicle.mini.cooper'), (10.0, 'vehicle.nissan.patrol'), (17.5, 'vehicle.lincoln.mkz')):
        v = s.spawn_vehicle(bp, lane.previous(d)[0].transform)
        if v:
            queue_cars.append(v)
    taxi = s.spawn_vehicle('vehicle.taxi.ford', lane.previous(48.0)[0].transform, autopilot=False)
    assert taxi and queue_cars, 'spawn failed'
    s.tm.ignore_vehicles_percentage(taxi, 100)
    s.tm.vehicle_percentage_speed_difference(taxi, -30)
    s.tm.auto_lane_change(taxi, False)
    s.spawn_traffic(20, avoid=[center], avoid_radius=80, base_types=('car',))
    hits = []
    col = s.track(s.world.spawn_actor(s.world.get_blueprint_library().find('sensor.other.collision'),
                                      carla.Transform(), attach_to=taxi))
    col.listen(lambda e: hits.append((e.timestamp, e.other_actor.type_id, e.other_actor.id)))
    # side-on camera at the queue
    q = lane.previous(14.0)[0].transform
    eye = q.location + q.get_right_vector() * 14.0 + q.get_forward_vector() * -8.0 + carla.Location(z=4.5)
    s.clip(look_at(eye, q.location + carla.Location(z=0.5)), fov=75)
    s.tick(int(1.0 * FPS))           # queue settles
    print('[v5.9] recording to', a.log)
    print(s.client.start_recorder(a.log, True))
    t0 = s.world.get_snapshot().timestamp.elapsed_seconds
    tl0 = taxi.get_location()
    taxi.set_autopilot(True, a.tm_port)   # released only once the recorder runs
    s.tm.ignore_vehicles_percentage(taxi, 100)

    def calm_after_hit(t):
        if hits and not calm_after_hit.done:   # after the impact, back to normal caution
            s.tm.ignore_vehicles_percentage(taxi, 0)
            calm_after_hit.done = True
    calm_after_hit.done = False
    try:
        s.run(a.seconds, calm_after_hit)
    finally:
        s.client.stop_recorder()
        first = hits[0] if hits else None
        meta = {'log': a.log, 'taxi_recorded_id': taxi.id, 'taxi_type': taxi.type_id,
                'queue_ids': [v.id for v in queue_cars],
                'taxi_start': [tl0.x, tl0.y, tl0.z],
                'first_hit_time_in_log': (first[0] - t0) if first else None,
                'first_hit_other': first[1] if first else None}
        json.dump(meta, open(META, 'w'), indent=2)
        print('[v5.9] taxi id %d; collisions seen by its sensor: %d; first at t=%s s (%s)'
              % (taxi.id, len(hits), '%.2f' % meta['first_hit_time_in_log'] if first else '-',
                 meta['first_hit_other']))
        s.close()


def query():
    c = carla.Client(a.host, a.port)
    c.set_timeout(60.0)
    info = c.show_recorder_file_info(a.log, False)
    cols = c.show_recorder_collisions(a.log, 'v', 'v')
    open(os.path.join(CAPS, 'v59_file_info.txt'), 'w').write(info)
    open(os.path.join(CAPS, 'v59_collisions.txt'), 'w').write(cols)
    print(info.split('Frame 1')[0][:1500])
    print(cols)


def first_collision_time(text, actor_id):
    # rows look like:   "    12.3     v v     123 vehicle.taxi.ford     456 vehicle.mini.cooper"
    best = None
    for line in text.splitlines():
        m = re.match(r'\s*([\d.]+)\s+\S\s+\S\s+(\d+)\s+\S+\s+(\d+)\s+\S+', line)
        if m and actor_id in (int(m.group(2)), int(m.group(3))):
            t = float(m.group(1))
            best = t if best is None else min(best, t)
    return best


def replay():
    meta = json.load(open(META))
    c = carla.Client(a.host, a.port)
    c.set_timeout(60.0)
    cols = c.show_recorder_collisions(a.log, 'v', 'v')
    t_hit = first_collision_time(cols, meta['taxi_recorded_id'])
    if t_hit is None:
        t_hit = meta['first_hit_time_in_log']
    start = 0.0 if t_hit < 8.0 else t_hit - 6.0
    # the replay recreates the recorded actors, so clear the scene first
    w = c.get_world()
    c.apply_batch_sync([carla.command.DestroyActor(x.id) for x in w.get_actors().filter('vehicle.*')], False)
    s = Session(a)
    print('[v5.9] first collision at %.2f s in the log; replaying from %.2f s at x%.2f'
          % (t_hit, start, a.time_factor))
    print(c.replay_file(a.log, start, 10.0, meta['taxi_recorded_id']))
    c.set_replayer_time_factor(a.time_factor)
    s.tick(3)
    taxis = [v for v in s.world.get_actors().filter(meta['taxi_type'])]
    assert taxis, 'replayed taxi not found'
    # the replayed crash taxi is the one at the recorded taxi's position at replay start
    ref = carla.Location(*meta['taxi_start']) if start == 0.0 else None
    taxi = min(taxis, key=lambda v: v.get_location().distance(ref)) if ref else taxis[0]
    print('[v5.9] following replayed actor %d (%.1f m from the recorded start)'
          % (taxi.id, taxi.get_location().distance(ref) if ref else -1))
    s.clip(carla.Transform(carla.Location(x=-7.0, y=-2.5, z=2.6), carla.Rotation(pitch=-8, yaw=15)),
           attach_to=taxi, warmup=0.5)
    try:
        s.run(10.0 / a.time_factor - 1.0)
    finally:
        c.stop_replayer(False)
        s.close()
        # CARLA 1.0: stop_replayer(False) leaves replayed actors behind; sweep them
        c.apply_batch_sync([carla.command.DestroyActor(x.id)
                            for x in c.get_world().get_actors().filter('vehicle.*')], False)


{'record': record, 'query': query, 'replay': replay}[a.cmd]()
