"""Find the moments worth filming in a v53_iai_behaviors.py run (no server needed).

Reads <run>.csv (every agent, every 0.1 s step) and Town10's OpenDRIVE from the repo, and
lists, by time:
  LANE_CHANGE   a car moves to another lane of the same road outside a junction
  ONCOMING      a car drives in a lane of the opposite direction (overtaking, going around)
  PASS_STALL    a car gets from behind the broken-down car to ahead of it (mode stall)
  CLOSE         two moving cars come within --close m of each other (squeezing in, merging)
  CREEP         a car stops (< 0.3 m/s) at a junction entry for > 1 s, then goes (gap acceptance)

  python3 iai_events.py ../captures/v53_iai_behaviors/stall.csv [--close 3.5]

Each line: time, kind, actor id(s), position. Film one with
  python3 replay_capture.py --log <run>.log --start T-3 --seconds 12 --follow-id ID ...
or --cam X,Y,Z,TX,TY,TZ for a fixed camera on that spot.
"""
import argparse
import collections
import csv
import math
import os

import carla

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('csv')
p.add_argument('--xodr', default=os.path.join(os.environ.get('CARLA_ROOT', '/home/adas/CARLA/carla'),
               'Unreal/CarlaUnreal/Content/Carla/Maps/OpenDrive/Town10HD_Opt.xodr'))
p.add_argument('--close', type=float, default=3.5, help='centre distance for CLOSE, m')
p.add_argument('--min-speed', type=float, default=1.0, help='both cars faster than this for CLOSE, m/s')
a = p.parse_args()

cmap = carla.Map('Town10HD_Opt', open(a.xodr).read())
rows = list(csv.DictReader(open(a.csv)))
by_step = collections.defaultdict(list)
tracks = collections.defaultdict(list)
stalled = None
for r in rows:
    r = {k: float(v) for k, v in r.items()}
    r['id'] = int(r['id'])
    by_step[int(r['step'])].append(r)
    tracks[r['id']].append(r)
    if r['stalled']:
        stalled = r['id']

events = []


def lane_of(x, y):
    wp = cmap.get_waypoint(carla.Location(x, y, 0), project_to_road=True)
    return wp


# per-car: lane changes, oncoming lanes, creeping at junction entries
for cid, tr in tracks.items():
    if cid == stalled:
        continue
    last_key, onc_since, stop_since = None, None, None
    for r in tr:
        wp = lane_of(r['x'], r['y'])
        if wp is None:
            continue
        lane_yaw = wp.transform.rotation.yaw
        dyaw = abs((r['yaw_deg'] - lane_yaw + 180) % 360 - 180)
        if not wp.is_junction:
            key = (wp.road_id, wp.section_id, wp.lane_id)
            if last_key and key[:2] == last_key[:2] and key[2] != last_key[2] and r['speed'] > 1:
                events.append((r['t'], 'LANE_CHANGE', str(cid), r['x'], r['y'],
                               'lane %d -> %d' % (last_key[2], key[2])))
            last_key = key
            # heading against the lane it is in: on the oncoming side
            if dyaw > 120 and r['speed'] > 1:
                onc_since = onc_since if onc_since is not None else r['t']
            else:
                if onc_since is not None and r['t'] - onc_since >= 0.5:
                    events.append((onc_since, 'ONCOMING', str(cid), r['x'], r['y'],
                                   'for %.1f s' % (r['t'] - onc_since)))
                onc_since = None
        # stopped just before a junction, then going again
        nxt = wp.next(6.0)
        near_junction = (not wp.is_junction) and nxt and nxt[0].is_junction
        if near_junction and r['speed'] < 0.3:
            stop_since = stop_since if stop_since is not None else r['t']
        elif stop_since is not None and r['speed'] > 1.5:
            if r['t'] - stop_since > 1.0:
                events.append((stop_since, 'CREEP', str(cid), r['x'], r['y'],
                               'waited %.1f s, then went' % (r['t'] - stop_since)))
            stop_since = None

# passing the broken-down car
if stalled is not None:
    s0 = tracks[stalled][0]
    fx, fy = math.cos(math.radians(s0['yaw_deg'])), math.sin(math.radians(s0['yaw_deg']))
    for cid, tr in tracks.items():
        if cid == stalled:
            continue
        prev = None
        for r in tr:
            dx, dy = r['x'] - s0['x'], r['y'] - s0['y']
            along, lat = dx * fx + dy * fy, -dx * fy + dy * fx
            same_way = abs((r['yaw_deg'] - s0['yaw_deg'] + 180) % 360 - 180) < 60
            if abs(lat) < 6 and abs(along) < 15 and same_way:
                if prev is not None and prev < 0 <= along:
                    events.append((r['t'], 'PASS_STALL', str(cid), r['x'], r['y'],
                                   'lateral offset %.1f m when alongside' % lat))
                prev = along
            else:
                prev = None if abs(along) >= 15 else prev

# close encounters between moving cars
seen = {}
for step in sorted(by_step):
    rs = [r for r in by_step[step] if r['speed'] > a.min_speed and r['id'] != stalled]
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            d = math.hypot(rs[i]['x'] - rs[j]['x'], rs[i]['y'] - rs[j]['y'])
            if d < a.close:
                pair = tuple(sorted((rs[i]['id'], rs[j]['id'])))
                if pair not in seen or rs[i]['t'] - seen[pair] > 5:
                    events.append((rs[i]['t'], 'CLOSE', '%d+%d' % pair, rs[i]['x'], rs[i]['y'],
                                   '%.1f m apart at %.0f/%.0f km/h' % (d, 3.6 * rs[i]['speed'], 3.6 * rs[j]['speed'])))
                seen[pair] = rs[i]['t']

kinds = collections.Counter(e[1] for e in events)
print('# %s: %d cars, %.1f s, broken-down car %s' % (os.path.basename(a.csv), len(tracks),
      max(by_step) * 0.1, stalled))
print('# ' + ', '.join('%s %d' % kv for kv in sorted(kinds.items())))
for t, kind, ids, x, y, note in sorted(events):
    print('%6.1f s  %-11s %-11s (%7.1f, %6.1f)  %s' % (t, kind, ids, x, y, note))
