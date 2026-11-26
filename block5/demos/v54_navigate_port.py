"""V5.4 - "Take the ego to the port": a BehaviorAgent drives the ego to the seafront.

Town10's waterfront (the promenade with the pier) runs along x ~ -105. The ego
starts on the north side of town and a BehaviorAgent plans the route, follows
it, obeys lights and avoids the background traffic until it arrives.

Live equivalent prompt: "take the ego to the port"
  -> navigate-to:  navigate.py go --to=-105,70,1 --agent behavior
"""
import os
import sys

import carla
from common import parser, Session

sys.path.append(os.path.join(os.environ.get('CARLA_ROOT', '/home/adas/CARLA/carla'), 'PythonAPI', 'carla'))
from agents.navigation.behavior_agent import BehaviorAgent  # noqa: E402

p = parser(__doc__, seconds=150)
p.add_argument('--view', choices=['chase', 'high'], default='chase')
p.add_argument('--behavior', default='normal', choices=['cautious', 'normal', 'aggressive'])
p.add_argument('--no-draw', action='store_true', help='do not draw the planned route')
a = p.parse_args()
s = Session(a)
w, m = s.world, s.map

start = m.get_waypoint(carla.Location(100, 60, 0)).transform
dest = m.get_waypoint(carla.Location(-105, 70, 0)).transform.location
ego = s.spawn_vehicle('vehicle.lincoln.mkz', start, autopilot=False, role='hero', color='20,90,200')
assert ego, 'could not spawn the ego'
s.spawn_traffic(35, avoid=[start.location], avoid_radius=30, base_types=('car', 'van'))
s.tick()

agent = BehaviorAgent(ego, behavior=a.behavior)
agent.set_destination(dest)
route = agent.get_local_planner().get_plan()
length = sum(route[i][0].transform.location.distance(route[i + 1][0].transform.location)
             for i in range(len(route) - 1))
print('[v5.4] route planned: %d waypoints, %.0f m' % (len(route), length))
if not a.no_draw:
    for i in range(len(route) - 1):
        l1 = route[i][0].transform.location + carla.Location(z=0.3)
        l2 = route[i + 1][0].transform.location + carla.Location(z=0.3)
        w.debug.draw_line(l1, l2, thickness=0.25, color=carla.Color(0, 160, 255), life_time=a.seconds + 10)
    w.debug.draw_point(dest + carla.Location(z=1.0), size=0.4, color=carla.Color(255, 60, 0), life_time=a.seconds + 10)

if a.view == 'chase':
    cam = s.clip(carla.Transform(carla.Location(x=-8.0, z=3.5), carla.Rotation(pitch=-12)), attach_to=ego)
else:
    cam = s.clip(carla.Transform(carla.Location(x=-18.0, z=14.0), carla.Rotation(pitch=-35)), attach_to=ego)

state = {'arrived_at': None}


def step(t):
    if state['arrived_at'] is not None:
        ego.apply_control(carla.VehicleControl(brake=1.0))
        return
    if agent.done():
        state['arrived_at'] = t
        print('[v5.4] arrived after %.1f s of simulated time' % t)
        return
    ego.apply_control(agent.run_step())


try:
    def guarded(t):
        step(t)
        if state['arrived_at'] is not None and t > state['arrived_at'] + 3.0:
            s._stop = True
    s.run(a.seconds, guarded)
    if state['arrived_at'] is None:
        print('[v5.4] did NOT arrive within %.0f s; %.0f m to go'
              % (a.seconds, ego.get_location().distance(dest)))
finally:
    s.close()
