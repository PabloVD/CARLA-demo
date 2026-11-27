""" CutInFromRight
A car in the right lane, ahead of the ego, cuts into the ego's lane when the ego
closes in; the ego brakes for it. Scenic version of ScenarioRunner's removed
CutInFrom_right_Lane config.
"""

import os
param map = os.path.join(os.environ['SCENARIO_RUNNER_ROOT'], 'srunner/scenic/assets/Town10HD_Opt.xodr')  # source env.sh first
param carla_map = 'Town10HD_Opt'
param timestep = 0.1
model srunner.scenic.models.model

EGO_MODEL = 'vehicle.lincoln.mkz'
EGO_SPEED = 10          # m/s
CUTIN_SPEED = 7         # m/s, slower so the ego closes the gap
CUTIN_TRIGGER = Range(7, 10)   # gap to the ego (m) at which it changes lane
EGO_BRAKE_DIST = 8      # ego brakes when anything is this close ahead

behavior EgoBehavior():
    try:
        do FollowLaneBehavior(target_speed=EGO_SPEED)
    interrupt when withinDistanceToAnyObjs(self, EGO_BRAKE_DIST):
        take SetBrakeAction(1)

behavior CutInBehavior(trigger):
    do FollowLaneBehavior(target_speed=CUTIN_SPEED) until (distance from self to ego) < trigger
    do LaneChangeBehavior(laneSectionToSwitch=self.laneSection._laneToLeft, target_speed=CUTIN_SPEED)
    do FollowLaneBehavior(target_speed=CUTIN_SPEED)

# Only lane *sections* know their neighbours, so select on sections.
laneSecs = []
for lane in network.lanes:
    for sec in lane.sections:
        if sec._laneToRight != None:
            laneSecs.append(sec)
assert len(laneSecs) > 0, 'no lane section with a right neighbour on Town10HD_Opt'
initLaneSec = Uniform(*laneSecs)
adjacentLane = initLaneSec._laneToRight
ego_spawn = new OrientedPoint on initLaneSec.centerline

ego = new Car at ego_spawn,
    with blueprint EGO_MODEL,
    with behavior EgoBehavior()

cutin_car = new Car on adjacentLane.centerline,
    with blueprint 'vehicle.dodge.charger',
    with behavior CutInBehavior(CUTIN_TRIGGER)

# Ahead of the ego in the right lane, same direction, with room to merge.
require 12 <= (distance from ego to cutin_car) <= 25
require (relative position of cutin_car from ego).y > 10
require abs(relative heading of cutin_car from ego) < 15 deg
require (distance from cutin_car to intersection) > 15
terminate when (distance to ego_spawn) > 80
