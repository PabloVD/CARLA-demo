"""V5.2a - Traffic Manager per-vehicle tuning: "make that car go 30% faster and run the red lights".

Central Town10 junction. The approach light is held red. A normal TM car
stops in lane 1; the red car in lane 2 gets, at t=3 s, exactly what the
control-traffic skill applies:
    tm.vehicle_percentage_speed_difference(car, -30)   # negative = faster
    tm.ignore_lights_percentage(car, 100)
and drives through on red while the cross traffic has green.

Live equivalent prompt: "make that car go 30% faster and run the red lights"
  -> control-traffic:  traffic.py vehicle --id <id> --speed-diff -30 --ignore-lights 100
"""
import carla
from common import parser, Session, look_at, junction_of

p = parser(__doc__, seconds=25)
p.add_argument('--view', choices=['overview', 'chase'], default='overview')
p.add_argument('--tune-at', type=float, default=3.0)
a = p.parse_args()
s = Session(a)
w, m = s.world, s.map

# --- the junction: road 16 heads +y into it, held by the light whose stop line is there
tls = list(w.get_actors().filter('traffic.traffic_light'))
red_tl = min(tls, key=lambda t: min(sw.transform.location.distance(carla.Location(-50, -8, 0))
                                    for sw in t.get_stop_waypoints()))
stops = sorted(red_tl.get_stop_waypoints(), key=lambda sw: abs(sw.lane_id))
junc = junction_of(stops[0])
center = junc.bounding_box.location
group = red_tl.get_group_traffic_lights()
approach_yaw = stops[0].transform.rotation.yaw
for tl in group:
    sy = tl.get_stop_waypoints()[0].transform.rotation.yaw
    diff = abs(((sy - approach_yaw + 180) % 360) - 180)
    parallel = diff < 30 or diff > 150
    tl.set_state(carla.TrafficLightState.Red if parallel else carla.TrafficLightState.Green)
    tl.freeze(True)
print('[v5.2a] light %d held red; junction centre %.0f,%.0f' % (red_tl.id, center.x, center.y))

# --- actors
lane1, lane2 = stops[0], stops[1]
neighbour = s.spawn_vehicle('vehicle.lincoln.mkz', lane1.previous(30.0)[0].transform, color='40,40,40')
car = s.spawn_vehicle('vehicle.tesla.model3', lane2.previous(55.0)[0].transform, color='200,10,10')
s.tm.vehicle_percentage_speed_difference(neighbour, 0)
# cross traffic, so the red is visibly red for everybody else
for tl in group:
    if tl.state == carla.TrafficLightState.Green:
        for sw in tl.get_stop_waypoints():
            for d in (15.0, 35.0, 55.0):
                prev = sw.previous(d)
                if prev:
                    s.spawn_vehicle(s.vehicle_bps(('car',))[int(d) % 7], prev[0].transform)
s.spawn_traffic(25, avoid=[center], avoid_radius=70)
assert car and neighbour, 'could not spawn the demo cars'

if a.view == 'chase':
    cam = s.clip(carla.Transform(carla.Location(x=-7.5, z=3.2), carla.Rotation(pitch=-10)), attach_to=car)
else:
    bt = lane2.previous(42.0)[0].transform
    eye = bt.location - bt.get_right_vector() * 9.0 + carla.Location(z=13)
    cam = s.clip(look_at(eye, center + carla.Location(z=-2)), fov=65)

tuned = {'done': False}


def step(t):
    if not tuned['done'] and t >= a.tune_at:
        s.tm.vehicle_percentage_speed_difference(car, -30)
        s.tm.ignore_lights_percentage(car, 100)
        tuned['done'] = True
        print('[v5.2a] t=%.1fs tuned vehicle %d: +30%% speed, ignores lights' % (t, car.id))


try:
    s.run(a.seconds, step)
    loc = car.get_location()
    passed = (loc - lane2.transform.location).dot(lane2.transform.get_forward_vector()) > 0
    n_loc = neighbour.get_location()
    n_wait = (n_loc - lane1.transform.location).dot(lane1.transform.get_forward_vector()) < 0
    print('[v5.2a] red car crossed the stop line: %s; neighbour still waiting: %s' % (passed, n_wait))
finally:
    s.close()
