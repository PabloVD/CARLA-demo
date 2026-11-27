""" MergeFromRight
A car in the right lane merges in front of the ego (block 5.6; same scenario
as the agentic V2.5 'Scenarios' case).

Generated with Skills/scenic/create-scenic-scenario (scaffold_scenic.py, spec
merge_from_right.json), then extended by hand with the actual merge: the
generated file only placed the car in the right lane. What is random, so every
sample is a different merge: where the merge happens on the map, how far ahead
the merging car starts, both speeds, and how long it waits before merging.
"""

import os
param map = os.path.join(os.environ['SCENARIO_RUNNER_ROOT'], 'srunner/scenic/assets/Town10HD_Opt.xodr')  # source env.sh first
param carla_map = 'Town10HD_Opt'
param timestep = 0.05
model srunner.scenic.models.model

EGO_MODEL = 'vehicle.lincoln.mkz'
EGO_SPEED = Range(8, 11)
MERGE_SPEED = Range(6, 9)
MERGE_DELAY = Range(0.5, 3.0)
BRAKE_DIST = 9

behavior EgoBehavior():
    try:
        do FollowLaneBehavior(target_speed=EGO_SPEED)
    interrupt when withinDistanceToObjsInLane(self, BRAKE_DIST):
        take SetBrakeAction(0.8)

behavior MergeBehavior(speed, delay):
    do FollowLaneBehavior(target_speed=speed) for delay seconds
    do LaneChangeBehavior(laneSectionToSwitch=self.laneSection._laneToLeft, target_speed=speed)
    do FollowLaneBehavior(target_speed=speed)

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

merging_car = new Car on adjacentLane.centerline,
    with behavior MergeBehavior(MERGE_SPEED, MERGE_DELAY),
    with blueprint 'vehicle.tesla.model3',
    with color Color(0.8, 0.05, 0.05)

require (relative position of merging_car from ego).y > 4
require (distance from ego to merging_car) < 16
require (distance to intersection) > 40
require (distance from merging_car to intersection) > 30
terminate when (distance to ego_spawn) > 70
