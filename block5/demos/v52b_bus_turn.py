"""V5.2b - Heavy vehicles turning at a junction without leaving their lane.

A bus turns left from the inner lane and a truck turns right from the outer
lane of the central Town10 junction, both on Traffic Manager autopilot
(routes forced with tm.set_route). Top-down camera. The script measures how far
each vehicle's centre strays from the centre of the lane it is in, and prints
the maximum.
"""
import carla
from common import parser, Session, junction_of

p = parser(__doc__, seconds=18)
p.add_argument('--view', choices=['top', 'high'], default='top')
a = p.parse_args()
s = Session(a)
w, m = s.world, s.map

tls = list(w.get_actors().filter('traffic.traffic_light'))
go_tl = min(tls, key=lambda t: min(sw.transform.location.distance(carla.Location(-50, -8, 0))
                                   for sw in t.get_stop_waypoints()))
stops = sorted(go_tl.get_stop_waypoints(), key=lambda sw: abs(sw.lane_id))
center = junction_of(stops[0]).bounding_box.location
for tl in go_tl.get_group_traffic_lights():
    tl.set_state(carla.TrafficLightState.Green if tl.id == go_tl.id else carla.TrafficLightState.Red)
    tl.freeze(True)

bus = s.spawn_vehicle('vehicle.fuso.mitsubishi', stops[0].previous(24.0)[0].transform)
truck = s.spawn_vehicle('vehicle.carlacola.actors', stops[1].previous(18.0)[0].transform)
assert bus and truck, 'could not spawn the bus/truck'
s.tm.set_route(bus, ['Left', 'Straight'])
s.tm.set_route(truck, ['Right', 'Straight'])
for v in (bus, truck):
    s.tm.vehicle_percentage_speed_difference(v, 20)  # a calm 20% under the limit
s.spawn_traffic(25, avoid=[center], avoid_radius=70, base_types=('car',))

if a.view == 'top':
    cam = s.clip(carla.Transform(center + carla.Location(z=48), carla.Rotation(pitch=-90, yaw=0)), fov=70)
else:
    cam = s.clip(carla.Transform(center + carla.Location(x=-40, y=-35, z=30),
                                 carla.Rotation(pitch=-35, yaw=40)), fov=70)

worst = {bus.id: 0.0, truck.id: 0.0}


def step(t):
    if t < 0.5:  # a fresh actor reports (0,0,0) until its first physics step
        return
    for v in (bus, truck):
        loc = v.get_location()
        wp = m.get_waypoint(loc, project_to_road=True, lane_type=carla.LaneType.Driving)
        d = loc.distance(wp.transform.location) if wp else 99.0
        worst[v.id] = max(worst[v.id], d)


try:
    s.run(a.seconds, step)
    print('[v5.2b] max distance from lane centre: bus %.2f m, truck %.2f m (lane width ~3.5 m)'
          % (worst[bus.id], worst[truck.id]))
finally:
    s.close()
