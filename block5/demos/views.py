"""Named camera poses shared by the takes, so TM and Inverted AI are filmed identically."""
import carla
from common import look_at

JUNCTION = carla.Location(-48, 20, 0)
STALL = carla.Location(-5.0, 69.7, 0)   # v53_iai_behaviors.py stall / v53b_tm_stall.py: eastbound lane of road 12   # central Town10 junction (Inverted AI's default map centre is -50,20)

VIEWS = {
    # oblique look over the central junction
    'junction': lambda: look_at(carla.Location(-95, 24, 24), JUNCTION),
    # straight down on the junction
    'top': lambda: carla.Transform(JUNCTION + carla.Location(z=55), carla.Rotation(pitch=-90)),
    # wide aerial over downtown
    'aerial': lambda: look_at(carla.Location(-110, -20, 60), carla.Location(-20, 40, 0)),
    # the broken-down car on the north street (road 12, one lane each way), seen from behind and above
    'stall': lambda: look_at(STALL + carla.Location(x=-32, y=10, z=16), STALL + carla.Location(x=6, y=-1)),
}
