"""Shared helpers for the block 5 demo takes.

Every take is ONE process that owns the synchronous clock, its own Traffic
Manager and (optionally) the capture camera. Splitting those across processes
freezes the TM (see Skills/python-api/spawn-vehicles, "The TM cannot be driven
by another client's tick").

Live take:   python3 v51_fill_city.py            (spectator follows the shot)
Backup clip: python3 v51_fill_city.py --clip ../clips/V5.1_fill_city.mp4
"""
import argparse
import os
import queue
import random
import signal
import subprocess
import sys

import carla

FPS = 20
DT = 1.0 / FPS
W, H = 1920, 1080


def parser(desc, seconds):
    p = argparse.ArgumentParser(description=desc)
    p.add_argument('--host', default=os.environ.get('CARLA_HOST', '127.0.0.1'))
    p.add_argument('--port', type=int, default=int(os.environ.get('CARLA_PORT', 2000)))
    p.add_argument('--tm-port', type=int, default=int(os.environ.get('TM_PORT', 8000)))
    p.add_argument('--seed', type=int, default=7)
    p.add_argument('--seconds', type=float, default=seconds, help='simulated seconds')
    p.add_argument('--clip', help='write an mp4 backup clip here (1920x1080, 20 fps)')
    p.add_argument('--no-spectator', action='store_true',
                   help='do not move the server window camera with the shot')
    return p


class Clip:
    """RGB camera in lock-step with the clock, piped straight into ffmpeg."""

    def __init__(self, session, path, transform, attach_to=None, fov=90,
                 attachment=carla.AttachmentType.Rigid):
        w = session.world
        bp = w.get_blueprint_library().find('sensor.camera.rgb')
        bp.set_attribute('image_size_x', str(W))
        bp.set_attribute('image_size_y', str(H))
        bp.set_attribute('fov', str(fov))
        bp.set_attribute('sensor_tick', '0.0')
        self.cam = w.spawn_actor(bp, transform, attach_to=attach_to, attachment_type=attachment)
        session.track(self.cam)
        self.q = queue.Queue()
        self.cam.listen(self.q.put)
        self.ff = None
        self.path = path
        self.frames = 0
        if path:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            self.ff = subprocess.Popen(
                ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                 '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                 '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                 '-movflags', '+faststart', path],
                stdin=subprocess.PIPE)

    def grab(self, frame):
        """Consume the image for this world frame (and write it if recording)."""
        while True:
            img = self.q.get(timeout=10.0)
            if img.frame >= frame:
                break
        if self.ff:
            self.ff.stdin.write(bytes(img.raw_data))
            self.frames += 1

    def close(self):
        try:
            self.cam.stop()
        except RuntimeError:
            pass
        if self.ff:
            self.ff.stdin.close()
            self.ff.wait()
            print('[clip] %s: %d frames (%.1f s)' % (self.path, self.frames, self.frames / FPS))


class Session:
    def __init__(self, args):
        self.args = args
        random.seed(args.seed)
        self.client = carla.Client(args.host, args.port)
        self.client.set_timeout(60.0)
        self.world = self.client.get_world()
        self.map = self.world.get_map()
        self.bp = self.world.get_blueprint_library()
        self.orig = self.world.get_settings()
        if self.orig.synchronous_mode:
            sys.exit('The world is already synchronous: another client owns the clock. '
                     'Stop it first (this demo must own the clock).')
        s = self.world.get_settings()
        s.synchronous_mode = True
        s.fixed_delta_seconds = DT
        self.world.apply_settings(s)
        self.tm = self.client.get_trafficmanager(args.tm_port)
        self.tm.set_synchronous_mode(True)
        self.tm.set_random_device_seed(args.seed)
        self.world.set_pedestrians_seed(args.seed)
        self.actors = []
        self.walker_ctrls = []
        self.clips = []
        self.frame = self.world.tick()
        self._stop = False
        signal.signal(signal.SIGINT, self._sigint)
        signal.signal(signal.SIGTERM, self._sigint)

    def _sigint(self, *_):
        self._stop = True

    # ---- bookkeeping
    def track(self, actor):
        if actor is not None:
            self.actors.append(actor)
        return actor

    def clip(self, transform, attach_to=None, warmup=1.5, **kw):
        c = Clip(self, self.args.clip, transform, attach_to=attach_to, **kw)
        # let auto-exposure settle before the first written frame (else a white flash)
        ff, c.ff = c.ff, None
        self.clips.append(c)
        self.tick(int(warmup * FPS))
        c.ff = ff
        return c

    def tick(self, n=1):
        for _ in range(n):
            self.frame = self.world.tick()
            for c in self.clips:
                c.grab(self.frame)
            if self.clips and not self.args.no_spectator:
                self.world.get_spectator().set_transform(self.clips[0].cam.get_transform())
        return self.frame

    def run(self, seconds, step=None):
        """Tick for `seconds` of simulated time; call step(t) every tick."""
        n = int(round(seconds * FPS))
        for i in range(n):
            if self._stop:
                break
            if step:
                step(i * DT)
            self.tick()

    # ---- spawning
    def vehicle_bps(self, base_types=('car',)):
        out = []
        for b in self.bp.filter('vehicle.*'):
            if b.has_attribute('base_type') and b.get_attribute('base_type').as_str() in base_types:
                out.append(b)
        return out

    def spawn_vehicle(self, bp, transform, autopilot=True, role=None, color=None):
        if isinstance(bp, str):
            bp = self.bp.find(bp)
        if role:
            bp.set_attribute('role_name', role)
        if bp.has_attribute('color'):
            bp.set_attribute('color', color or random.choice(bp.get_attribute('color').recommended_values))
        t = carla.Transform(transform.location + carla.Location(z=0.5), transform.rotation)
        v = self.world.try_spawn_actor(bp, t)
        if v is not None:
            self.track(v)
            if autopilot:
                v.set_autopilot(True, self.args.tm_port)
        return v

    def spawn_traffic(self, n, avoid=(), avoid_radius=25.0, base_types=('car', 'van', 'truck', 'bus')):
        sps = self.map.get_spawn_points()
        random.shuffle(sps)
        sps = [p for p in sps if all(p.location.distance(a) > avoid_radius for a in avoid)]
        bps = self.vehicle_bps(base_types)
        cars = [b for b in bps if b.get_attribute('base_type').as_str() == 'car']
        out = []
        for p in sps[:n]:
            # mostly cars, some heavy vehicles for variety
            bp = random.choice(cars if random.random() < 0.8 else bps)
            v = self.spawn_vehicle(bp, p)
            if v:
                out.append(v)
        return out

    def spawn_walkers(self, n, cross=0.1):
        bps = self.bp.filter('walker.pedestrian.*')
        locs = []
        for _ in range(n * 2):
            loc = self.world.get_random_location_from_navigation()
            if loc is not None:
                locs.append(loc)
        walkers = []
        for loc in locs:
            if len(walkers) >= n:
                break
            bp = random.choice(bps)
            if bp.has_attribute('is_invincible'):
                bp.set_attribute('is_invincible', 'false')
            w = self.world.try_spawn_actor(bp, carla.Transform(loc + carla.Location(z=2.0)))
            if w:
                walkers.append(self.track(w))
        self.tick()
        cbp = self.bp.find('controller.ai.walker')
        self.world.set_pedestrians_cross_factor(cross)
        ctrls = []
        for w in walkers:
            c = self.world.spawn_actor(cbp, carla.Transform(), attach_to=w)
            ctrls.append(c)
        self.walker_ctrls.extend(ctrls)
        self.tick()
        for c in ctrls:
            c.start()
            c.go_to_location(self.world.get_random_location_from_navigation())
            c.set_max_speed(1.0 + random.random() * 0.8)
        return walkers

    # ---- cleanup
    def close(self):
        for c in self.clips:
            c.close()
        for c in self.walker_ctrls:
            try:
                c.stop()
            except RuntimeError:
                pass
        ids = [c.id for c in self.walker_ctrls] + [a.id for a in self.actors]
        try:
            self.world.reset_all_traffic_lights()
            for tl in self.world.get_actors().filter('traffic.traffic_light'):
                tl.freeze(False)
        except RuntimeError:
            pass
        self.tm.set_synchronous_mode(False)
        self.world.apply_settings(self.orig)
        if ids:
            self.client.apply_batch_sync([carla.command.DestroyActor(i) for i in ids], False)
        print('[done] destroyed %d actors, world back to async' % len(ids))


def junction_of(wp):
    """Walk forward from a waypoint until it enters a junction."""
    w = wp
    for _ in range(200):
        if w.is_junction:
            return w.get_junction()
        nxt = w.next(1.0)
        if not nxt:
            return None
        w = nxt[0]
    return None


def look_at(eye, target):
    import math
    d = target - eye
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    return carla.Transform(eye, carla.Rotation(pitch=pitch, yaw=yaw))
