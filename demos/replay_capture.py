"""Render any CARLA recorder log through a named camera view, in lock-step.

The replayer runs server-side, so it needs no Traffic Manager and no Inverted AI
key: an Inverted AI run recorded with `invertedai_traffic.py --record` can be
filmed afterwards from any angle (the recipe in Skills/python-api/read-sensor).

  python3 replay_capture.py --log ../captures/v53_iai/logs/carla_record.log \
      --view junction --start 10 --duration 30 --clip ../clips/V5.3a_iai_junction.mp4
"""
import carla
from common import parser, Session
from views import VIEWS

p = parser(__doc__, seconds=30)
p.add_argument('--log', required=True, help='absolute path on the server machine')
p.add_argument('--view', choices=sorted(VIEWS), default='junction')
p.add_argument('--cam', help='fixed camera X,Y,Z,TX,TY,TZ: at X,Y,Z looking at TX,TY,TZ (overrides --view)')
p.add_argument('--fov', type=float, default=75)
p.add_argument('--start', type=float, default=0.0)
p.add_argument('--time-factor', type=float, default=1.0)
p.add_argument('--follow-id', type=int, help='chase camera on this recorded actor id (replayed actors keep their ids)')
p.add_argument('--warmup', type=float, default=1.5, help='seconds rendered but not written (exposure, and tile streaming on Town12)')
p.add_argument('--no-parked', action='store_true',
               help="hide the map's parked cars (Car environment objects) while filming; Inverted AI never sees\n"
                    "them, so its cars drive through them. unload_map_layer(ParkedVehicles) does NOT hide them on 1.0")
p.add_argument('--follow-type', help='chase camera on the replayed actor of this type id (e.g. vehicle.lincoln.mkz)')
a = p.parse_args()
import os  # noqa: E402
a.log = os.path.abspath(a.log)

c = carla.Client(a.host, a.port)
c.set_timeout(600.0)  # a replay on Town12 loads the map first
w = c.get_world()
# a replay ADDS the recorded actors: clear vehicles and walkers first
ids = [x.id for x in w.get_actors() if x.type_id.startswith(('vehicle.', 'walker.', 'controller.', 'sensor.'))]
c.apply_batch_sync([carla.command.DestroyActor(i) for i in ids], False)

parked = []
if a.no_parked:
    parked = [o.id for o in w.get_environment_objects(carla.CityObjectLabel.Car)]
    w.enable_environment_objects(parked, False)
    print('[replay_capture] hid %d parked cars' % len(parked))
s = Session(a)
print(c.replay_file(a.log, a.start, a.seconds * a.time_factor, a.follow_id or 0))
c.set_replayer_time_factor(a.time_factor)
s.tick(2)
if a.follow_id:
    tgt = [s.world.get_actor(a.follow_id)]
    assert tgt[0] is not None, 'replayed actor %d not found' % a.follow_id
    s.clip(carla.Transform(carla.Location(x=-11.0, z=5.5), carla.Rotation(pitch=-17)), attach_to=tgt[0], fov=80, warmup=a.warmup)
elif a.follow_type:
    tgt = list(s.world.get_actors().filter(a.follow_type))
    assert tgt, 'no replayed %s' % a.follow_type
    s.clip(carla.Transform(carla.Location(x=-11.0, z=5.5), carla.Rotation(pitch=-17)), attach_to=tgt[0], fov=80, warmup=a.warmup)
else:
    if a.cam:
        from common import look_at
        v = [float(x) for x in a.cam.split(',')]
        s.clip(look_at(carla.Location(*v[:3]), carla.Location(*v[3:6])), fov=a.fov, warmup=a.warmup)
    else:
        s.clip(VIEWS[a.view](), fov=a.fov, warmup=a.warmup)
try:
    s.run(a.seconds)
finally:
    c.stop_replayer(False)
    s.close()
    # CARLA 1.0: stop_replayer(False) leaves the replayed actors behind
    w = c.get_world()
    ids = [x.id for x in w.get_actors() if x.type_id.startswith(('vehicle.', 'walker.', 'controller.'))]
    c.apply_batch_sync([carla.command.DestroyActor(i) for i in ids], False)
    print('[replay_capture] swept %d replayed actors' % len(ids))
    if parked:
        w.enable_environment_objects(parked, True)
        print('[replay_capture] parked cars shown again')
