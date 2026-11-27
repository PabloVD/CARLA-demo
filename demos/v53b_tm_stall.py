"""V5.3 extra (TM side) - the same broken-down car under the Traffic Manager.

A parked car with its hazard lights on blocks the eastbound lane of Town10's north street
(road 12, one lane each way), at the same spot as `v53_iai_behaviors.py stall`. Traffic
Manager cars are placed behind it in that lane plus background traffic around. The TM
never uses the oncoming lane, so they queue behind it. Filmed from the shared 'stall' view.

  python3 v53b_tm_stall.py [--clip ../clips/V5.3d_stall_tm.mp4]
"""
import random

import carla
from common import parser, Session
from views import VIEWS, STALL

p = parser(__doc__, seconds=30)
p.add_argument('--queue', type=int, default=4, help='TM cars placed behind the broken-down car')
p.add_argument('--traffic', type=int, default=25)
p.add_argument('--view', choices=sorted(VIEWS), default='stall')
a = p.parse_args()
s = Session(a)
wp = s.map.get_waypoint(STALL)
assert wp.road_id == 12, 'expected Town10 road 12, got road %d (is Town10HD_Opt loaded?)' % wp.road_id
tf = wp.transform
tf.location.z += 0.3
stalled = s.spawn_vehicle('vehicle.dodgecop.charger', tf, autopilot=False, role='broken_down')
assert stalled, 'could not place the broken-down car'
stalled.apply_control(carla.VehicleControl(hand_brake=True, brake=1.0))
stalled.set_light_state(carla.VehicleLightState(
    carla.VehicleLightState.LeftBlinker | carla.VehicleLightState.RightBlinker | carla.VehicleLightState.Position))
cars = s.vehicle_bps(('car',))
n = 0
for d in range(14, 14 + 12 * a.queue * 2, 12):
    if n >= a.queue:
        break
    prev = wp.previous(float(d))
    if not prev:
        break
    t = prev[0].transform
    t.location.z += 0.3
    if s.spawn_vehicle(random.choice(cars), t):
        n += 1
s.spawn_traffic(a.traffic, avoid=[STALL], avoid_radius=60, base_types=('car',))
s.tick(int(3 * 20))   # let the queue close up before filming (not written)
s.clip(VIEWS[a.view](), fov=75)
try:
    s.run(a.seconds)
    ego_lane = [v for v in s.world.get_actors().filter('vehicle.*')
                if v.id != stalled.id and v.get_location().distance(STALL) < 40
                and s.map.get_waypoint(v.get_location()).lane_id == wp.lane_id]
    print('[v5.3d] TM: %d cars placed behind the broken-down car; %d still in its lane within 40 m'
          % (n, len(ego_lane)))
finally:
    s.close()
