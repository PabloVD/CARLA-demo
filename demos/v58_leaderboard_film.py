"""V5.8 helper - film a Leaderboard evaluation live, from a chase camera on the ego.

Replaying the Town12 recording does not work for this (the replay recreates only
the hero, and the 8x replay crashed the server; see README). So instead this
script films the evaluation itself: start it, then start the Leaderboard. It
waits for the actor with role_name 'hero', attaches a chase camera and writes
one frame per simulation step (the Leaderboard owns the synchronous clock, 20 Hz),
so the mp4 plays back in real simulated time. It never moves the spectator and
never ticks.

It also attaches a collision sensor to the ego and writes every hit, with the
video time, to <clip>.events.txt, so the editor can cut straight to them.

  python3 v58_leaderboard_film.py --clip ../clips/V5.8_leaderboard_full.mp4 &
  ROUTES=... bash run_leaderboard.sh ...
"""
import argparse
import os
import math
import queue
import subprocess
import time

import carla

W, H, FPS = 1920, 1080, 20

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('--host', default=os.environ.get('CARLA_HOST', '127.0.0.1'))
p.add_argument('--port', type=int, default=int(os.environ.get('CARLA_PORT', 2000)))
p.add_argument('--clip', required=True)
p.add_argument('--wait', type=float, default=3600, help='seconds to wait for the hero')
a = p.parse_args()
a.clip = os.path.abspath(a.clip)

client = carla.Client(a.host, a.port)
client.set_timeout(30.0)

# 1. wait for the hero (the Leaderboard loads Town12 first: the server may not answer for minutes)
t0 = time.time()
hero = None
while hero is None:
    if time.time() - t0 > a.wait:
        raise SystemExit('[film] no hero after %.0f s' % a.wait)
    try:
        world = client.get_world()
        heroes = [x for x in world.get_actors().filter('vehicle.*')
                  if x.attributes.get('role_name') == 'hero']
        hero = heroes[0] if heroes else None
    except RuntimeError:
        pass  # map loading
    if hero is None:
        time.sleep(2.0)
print('[film] hero %d (%s) on %s after %.0f s' % (hero.id, hero.type_id, world.get_map().name, time.time() - t0),
      flush=True)

# 2. chase camera + collision sensor
bp = world.get_blueprint_library().find('sensor.camera.rgb')
bp.set_attribute('image_size_x', str(W))
bp.set_attribute('image_size_y', str(H))
bp.set_attribute('fov', '80')
cam = world.spawn_actor(bp, carla.Transform(carla.Location(x=-11.0, z=5.5), carla.Rotation(pitch=-17)),
                        attach_to=hero)
col = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                        carla.Transform(), attach_to=hero)
frames = queue.Queue()
cam.listen(frames.put)
first = {}
events = open(a.clip + '.events.txt', 'w')
track = open(a.clip + '.track.csv', 'w')   # video time -> hero x, y (for lb_labels.py)
track.write('video_t,x,y\n')


def on_hit(e):
    f0 = first.get('frame')
    vt = (e.frame - f0) / FPS if f0 is not None else -1
    events.write('video %7.2f s  sim %8.2f s  ego hit %s (id %d)\n'
                 % (vt, e.timestamp, e.other_actor.type_id, e.other_actor.id))
    events.flush()


col.listen(on_hit)

ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                       '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                       '-movflags', '+faststart', a.clip], stdin=subprocess.PIPE)

# 3. write frames until the hero is gone (route finished) or nothing arrives for 10 min
n = 0
last = time.time()
try:
    while True:
        try:
            img = frames.get(timeout=5.0)
        except queue.Empty:
            alive = True
            try:
                alive = hero.is_alive
            except RuntimeError:
                alive = False
            if not alive or time.time() - last > 600:
                break
            continue
        first.setdefault('frame', img.frame)
        ff.stdin.write(bytes(img.raw_data))
        ct = img.transform   # the camera is 11 m behind the hero, on its heading
        yaw = math.radians(ct.rotation.yaw)
        track.write('%.2f,%.1f,%.1f\n' % (n / FPS, ct.location.x + 11.0 * math.cos(yaw),
                                          ct.location.y + 11.0 * math.sin(yaw)))
        n += 1
        last = time.time()
        if n % 1200 == 0:
            print('[film] %d frames (%.0f s of video)' % (n, n / FPS), flush=True)
finally:
    for s in (cam, col):
        try:
            s.stop()
            s.destroy()
        except RuntimeError:
            pass
    ff.stdin.close()
    ff.wait()
    events.close()
    track.close()
    print('[film] %s: %d frames (%.1f s)' % (a.clip, n, n / FPS), flush=True)
