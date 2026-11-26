"""V5.6 helper - drive and film the ScenarioRunner ego, headless.

ScenarioRunner spawns the ego (role_name 'hero') and waits for it to move; with
--scenario it accepts no agent. This is the headless stand-in for
`manual_control.py -a`: it waits for the hero, puts it on Traffic Manager
autopilot, and films a chase clip from the server frames (async world with a
fixed 0.05 s step, so every server frame is one 20 fps video frame).

Run it next to:  run_scenario.sh FollowLeadingVehicle_1   (no SYNC)
"""
import argparse
import os
import queue
import subprocess
import threading
import time

import carla

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--host', default='127.0.0.1')
p.add_argument('--port', type=int, default=2000)
p.add_argument('--tm-port', type=int, default=int(os.environ.get('TM_PORT', 8000)))
p.add_argument('--clip', help='mp4 to write (1920x1080, 20 fps)')
p.add_argument('--wait', type=float, default=180.0, help='seconds to wait for the hero')
p.add_argument('--speed-diff', type=float, default=-20.0, help='TM %% below the limit (negative = faster)')
a = p.parse_args()

c = carla.Client(a.host, a.port)
c.set_timeout(60.0)
deadline = time.time() + a.wait
hero = None
while time.time() < deadline and hero is None:
    try:  # ScenarioRunner reloads the map first; the server stalls while it loads
        w = c.get_world()
        for v in w.get_actors().filter('vehicle.*'):
            if v.attributes.get('role_name') == 'hero':
                hero = v
        if hero is None:
            w.wait_for_tick(5.0)
    except RuntimeError:
        time.sleep(1.0)
if hero is None:
    raise SystemExit('no hero vehicle appeared')
print('[driver] hero %d (%s) on %s' % (hero.id, hero.type_id, w.get_map().name))

s = w.get_settings()
if not s.synchronous_mode and s.fixed_delta_seconds != 0.05:
    s.fixed_delta_seconds = 0.05
    w.apply_settings(s)

tm = c.get_trafficmanager(a.tm_port)
hero.set_autopilot(True, a.tm_port)
tm.vehicle_percentage_speed_difference(hero, a.speed_diff)
tm.auto_lane_change(hero, False)

cam = ff = None
frames = [0]
if a.clip:
    bp = w.get_blueprint_library().find('sensor.camera.rgb')
    bp.set_attribute('image_size_x', '1920')
    bp.set_attribute('image_size_y', '1080')
    bp.set_attribute('fov', '90')
    cam = w.spawn_actor(bp, carla.Transform(carla.Location(x=-8.0, z=3.4), carla.Rotation(pitch=-11)),
                        attach_to=hero)
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                           '-s', '1920x1080', '-r', '20', '-i', '-', '-c:v', 'libx264', '-crf', '18',
                           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.clip], stdin=subprocess.PIPE)
    q = queue.Queue()
    skip = [30]  # exposure settling

    def writer():
        while True:
            img = q.get()
            if img is None:
                return
            if skip[0] > 0:
                skip[0] -= 1
                continue
            ff.stdin.write(bytes(img.raw_data))
            frames[0] += 1
    th = threading.Thread(target=writer, daemon=True)
    th.start()
    cam.listen(q.put)

try:
    while True:
        try:
            alive = hero.is_alive
        except RuntimeError:
            alive = False
        if not alive:
            break
        w.wait_for_tick(10.0)
except RuntimeError:
    pass  # world reloaded / scenario finished
finally:
    if cam is not None:
        try:
            cam.stop()
            cam.destroy()
        except RuntimeError:
            pass
        q.put(None)
        th.join()
        ff.stdin.close()
        ff.wait()
        print('[driver] clip %s: %d frames (%.1f s)' % (a.clip, frames[0], frames[0] / 20.0))
    print('[driver] hero gone, scenario over')
