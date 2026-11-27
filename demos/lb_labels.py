"""Burn the Leaderboard scenario names into a filmed route (no server needed).

Reads the route XML (scenario trigger points) and the <clip>.track.csv that
v58_leaderboard_film.py writes (video time -> hero x, y), finds when the hero
reaches each trigger point, and writes the clip again with a label per scenario,
then (optionally) a sped-up copy:

  python3 lb_labels.py --route ../leaderboard/routes_demo_clean.xml \
      --clip ../captures/v58_leaderboard_clean/full.mp4 --out ../clips/V5.8_leaderboard_full.mp4 \
      --fast 8 --fast-out ../clips/V5.8_leaderboard_route_8x.mp4

A label shows from --before s before the trigger to --after s after it (video time
of the full-speed clip), so at 8x the default 64 s stays on screen for 8 s.
"""
import argparse
import csv
import math
import re
import subprocess
import xml.etree.ElementTree as ET

NAMES = {  # CamelCase type -> spoken label
    'ParkingExit': 'Parking exit',
    'SignalizedJunctionLeftTurn': 'Left turn at a traffic light',
    'SignalizedJunctionRightTurn': 'Right turn at a traffic light',
    'NonSignalizedJunctionLeftTurn': 'Left turn, no traffic light',
    'NonSignalizedJunctionRightTurn': 'Right turn, no traffic light',
    'Accident': 'Accident ahead',
    'ConstructionObstacle': 'Road works ahead',
    'ParkedObstacle': 'Parked car in the lane',
    'VehicleTurningRoute': 'Cyclist at a turn',
    'DynamicObjectCrossing': 'Pedestrian crossing',
}

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('--route', required=True)
p.add_argument('--clip', required=True)
p.add_argument('--out', required=True)
p.add_argument('--radius', type=float, default=12.0, help='hero within this of the trigger point, m')
p.add_argument('--before', type=float, default=8.0)
p.add_argument('--after', type=float, default=56.0)
p.add_argument('--fast', type=float, default=0, help='also write a copy sped up this many times')
p.add_argument('--fast-out')
a = p.parse_args()

track = [(float(r['video_t']), float(r['x']), float(r['y'])) for r in csv.DictReader(open(a.clip + '.track.csv'))]
labels = []
for sc in ET.parse(a.route).getroot().iter('scenario'):
    tp = sc.find('trigger_point')
    tx, ty = float(tp.get('x')), float(tp.get('y'))
    hit = next((t for t, x, y in track if math.hypot(x - tx, y - ty) < a.radius), None)
    name = NAMES.get(sc.get('type'), re.sub(r'(?<!^)(?=[A-Z])', ' ', sc.get('type')))
    if hit is None:
        print('# %-35s never reached (closest %.0f m)' % (sc.get('name'),
              min(math.hypot(x - tx, y - ty) for _, x, y in track)))
        continue
    labels.append((max(0.0, hit - a.before), hit + a.after, name, hit))
    print('%7.1f s  %-35s %s' % (hit, sc.get('name'), name))

labels.sort()
for i in range(len(labels) - 1):  # never two labels at once: each ends where the next begins
    if labels[i][1] > labels[i + 1][0]:
        labels[i] = (labels[i][0], labels[i + 1][0]) + labels[i][2:]
font = subprocess.run(['fc-match', '-f', '%{file}', 'DejaVu Sans:bold'], capture_output=True, text=True).stdout
draws = ["drawtext=fontfile=%s:text='%s':x=40:y=h-110:fontsize=54:fontcolor=white:box=1:"
         "boxcolor=black@0.6:boxborderw=16:enable='between(t,%.2f,%.2f)'" % (font, n.replace("'", "’"), t0, t1)
         for t0, t1, n, _ in labels]
vf = ','.join(draws) or 'null'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', a.clip, '-vf', vf, '-c:v', 'libx264', '-crf', '20',
                '-pix_fmt', 'yuv420p', a.out], check=True)
print('[labels] %s (%d labels)' % (a.out, len(labels)))
if a.fast:
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', a.out, '-vf', 'setpts=PTS/%g' % a.fast, '-r', '20',
                    '-an', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', a.fast_out], check=True)
    print('[labels] %s (%gx)' % (a.fast_out, a.fast))
