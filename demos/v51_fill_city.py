"""V5.1 - From an empty city to a full one (Town10HD_Opt).

Empty for 3 s, then vehicles and pedestrians arrive in waves while a slow
aerial dolly crosses downtown. Live equivalent prompt (Agentic CARLA):
  "Fill Town10 with traffic and pedestrians"  -> spawn-vehicles, spawn-walkers
"""
import carla
from common import parser, Session, look_at

p = parser(__doc__, seconds=35)
p.add_argument('--vehicles', type=int, default=70)
p.add_argument('--walkers', type=int, default=60)
a = p.parse_args()
s = Session(a)

target = carla.Location(-45, 15, 0)
start, end = carla.Location(-105, -35, 42), carla.Location(-105, 55, 42)
cam = s.clip(look_at(start, target))

state = {'v': 0, 'w': 0}
WAVES_START, WAVE_EVERY = 3.0, 1.0


def step(t):
    k = t / a.seconds
    eye = start + (end - start) * k
    cam.cam.set_transform(look_at(eye, target))
    if t >= WAVES_START and abs((t - WAVES_START) % WAVE_EVERY) < 1e-6:
        if state['v'] < a.vehicles:
            state['v'] += len(s.spawn_traffic(min(8, a.vehicles - state['v'])))
        if state['w'] < a.walkers:
            state['w'] += len(s.spawn_walkers(min(10, a.walkers - state['w'])))


try:
    s.run(a.seconds, step)
    print('[v5.1] %d vehicles, %d walkers' % (state['v'], state['w']))
finally:
    s.close()
