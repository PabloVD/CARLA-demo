"""V5.3b (left half) - the Traffic Manager at the central junction, filmed with the
same 'junction' camera used for the Inverted AI replay, same vehicle and walker
counts, so the two halves of the side-by-side differ only in who drives.
"""
from common import parser, Session
from views import VIEWS, JUNCTION

p = parser(__doc__, seconds=40)
p.add_argument('--vehicles', type=int, default=30)
p.add_argument('--walkers', type=int, default=10)
p.add_argument('--view', choices=sorted(VIEWS), default='junction')
a = p.parse_args()
s = Session(a)
# spawn points inside Inverted AI's default 250 m x 250 m area around the junction
sps = [sp for sp in s.map.get_spawn_points()
       if abs(sp.location.x - JUNCTION.x) < 125 and abs(sp.location.y - JUNCTION.y) < 125]
import random  # noqa: E402
random.shuffle(sps)
n = 0
for sp in sps:
    if n >= a.vehicles:
        break
    if s.spawn_vehicle(random.choice(s.vehicle_bps(('car',))), sp):
        n += 1
s.spawn_walkers(a.walkers)
s.tick(int(8 * 20))   # let the traffic spread out before filming (not written)
s.clip(VIEWS[a.view](), fov=75)
try:
    s.run(a.seconds)
    print('[v5.3b] TM side: %d vehicles, %d walkers' % (n, a.walkers))
finally:
    s.close()
