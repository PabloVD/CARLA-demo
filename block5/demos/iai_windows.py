"""Find the stretches of a recorded traffic run where the cars ON CAMERA are moving (no server needed).

Reads one or more per-step CSVs (columns step, t, id, x, y, ..., speed), projects every car into a
named view (views.py) or a --cam pose, and scores each window by the share of the visible cars
moving faster than --moving m/s. With several CSVs (e.g. the TM and the Inverted AI side of
v53d_same_start.py) a window scores the WORST of them, so both sides are moving.

  python3 iai_windows.py ../captures/v53_iai_flow/flow.csv --view aerial --length 12 --top 3
  python3 iai_windows.py ../captures/v53d/iai.csv ../captures/v53d/tm.csv --view junction --length 30

Prints the best non-overlapping windows: start time (pass it to replay_capture.py --start), score,
and the mean number of cars in view.
"""
import argparse
import collections
import csv
import math

import carla
from common import look_at
from views import VIEWS

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('csv', nargs='+')
p.add_argument('--view', choices=sorted(VIEWS), default='aerial')
p.add_argument('--cam', help='X,Y,Z,TX,TY,TZ instead of --view')
p.add_argument('--fov', type=float, default=75, help='as replay_capture.py')
p.add_argument('--max-dist', type=float, default=160, help='ignore cars farther than this from the camera, m')
p.add_argument('--moving', type=float, default=2.0, help='m/s')
p.add_argument('--length', type=float, default=12, help='window, s')
p.add_argument('--top', type=int, default=3)
p.add_argument('--skip', type=float, default=1.0, help='ignore the first seconds (spawn settling)')
p.add_argument('--min-cars', type=float, default=4, help='windows with fewer cars in view on average are dropped')
a = p.parse_args()

if a.cam:
    v = [float(x) for x in a.cam.split(',')]
    cam = look_at(carla.Location(*v[:3]), carla.Location(*v[3:6]))
else:
    cam = VIEWS[a.view]()
inv = cam.get_inverse_matrix()
W, H = 1920, 1080
f = W / (2 * math.tan(math.radians(a.fov) / 2))


def visible(x, y, z=0.5):
    lx = inv[0][0] * x + inv[0][1] * y + inv[0][2] * z + inv[0][3]
    ly = inv[1][0] * x + inv[1][1] * y + inv[1][2] * z + inv[1][3]
    lz = inv[2][0] * x + inv[2][1] * y + inv[2][2] * z + inv[2][3]
    if lx < 1 or math.sqrt(lx * lx + ly * ly + lz * lz) > a.max_dist:
        return False
    u, v = W / 2 + f * ly / lx, H / 2 - f * lz / lx
    return 0 <= u < W and 0 <= v < H


def per_second(path):
    """t (rounded to 0.1 s) -> (cars in view, of which moving)."""
    out = collections.defaultdict(lambda: [0, 0])
    for r in csv.DictReader(open(path)):
        x, y = float(r['x']), float(r['y'])
        if visible(x, y):
            t = round(float(r['t']), 1)
            out[t][0] += 1
            out[t][1] += float(r['speed']) > a.moving
    return out


series = [per_second(c) for c in a.csv]
times = sorted(set.intersection(*[set(s) for s in series]))
if not times:
    raise SystemExit('no car of any CSV is in view; check --view/--cam and the map')
t_end = times[-1]
cands = []
t = a.skip
while t + a.length <= t_end + 1e-6:
    scores, counts = [], []
    for s in series:
        ts = [k for k in s if t <= k < t + a.length]
        n = sum(s[k][0] for k in ts)
        m = sum(s[k][1] for k in ts)
        scores.append(m / n if n else 0.0)
        counts.append(n / max(len(ts), 1))
    if min(counts) >= a.min_cars:
        cands.append((min(scores), t, counts))
    t = round(t + 0.5, 1)

cands.sort(reverse=True)
picked = []
for sc, t, counts in cands:
    if all(abs(t - u) >= a.length for _, u, _ in picked):
        picked.append((sc, t, counts))
    if len(picked) == a.top:
        break
print('# %s, view %s, %.0f s window, run length %.1f s'
      % (' + '.join(a.csv), a.cam or a.view, a.length, t_end))
for sc, t, counts in sorted(picked, key=lambda x: x[1]):
    print('start %5.1f s   moving %3.0f%%   cars in view %s'
          % (t, 100 * sc, ' / '.join('%.1f' % c for c in counts)))
