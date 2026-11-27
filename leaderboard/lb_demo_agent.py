"""Demo agent for the block 5 Leaderboard clip: the Leaderboard's npc_agent (BasicAgent along
the route) plus one yield rule, because the plain BasicAgent only brakes for cars that are
ALREADY on its path and so drives into crossing traffic at junctions.

Shoulder check: in its first 15 m (pulling out of a parking spot) it waits while a moving car
is beside it or up to 15 m behind it.

Side guard: a car alongside or up to 20 m behind that drifts toward our lane (it would reach
the lane edge within 1.5 s) makes the ego brake and let it in ahead.

Yield rule, near and inside junctions only: every step, take the next ~15 m of the ego's route; extrapolate every other moving
vehicle within 45 m at constant velocity for 3 s; if one would come within 2.6 m of that route
stretch before the ego clears it, brake. After 20 s standing still it accepts tighter gaps (0.8 s) and overrides BasicAgent's own junction
check until it is through the junction: the Leaderboard flow cars brake for a car pulling in. Vehicles behind the ego are ignored (otherwise traffic
following us would freeze us).

Like npc_agent it reads the dense route and the world directly, so it is a demo baseline, not a
valid Leaderboard submission. Speed: LB_DEMO_SPEED (km/h, default 30).
"""
import math
import os

import carla
from agents.navigation.basic_agent import BasicAgent

from leaderboard.autoagents.autonomous_agent import AutonomousAgent, Track
from leaderboard.scenariomanager.simulation_data import SimulationData

HORIZON, DT, NEAR, RANGE, AHEAD = 3.0, 0.25, 2.6, 45.0, 15.0
PATIENCE = 400          # steps (20 s) standing still before it accepts tighter gaps (horizon 0.8 s)
PULL_OUT = 15.0         # m from the start in which it checks over its shoulder before pulling out


def get_entry_point():
    return 'LbDemoAgent'


class LbDemoAgent(AutonomousAgent):

    def setup(self, path_to_conf_file):
        self.track = Track.SENSORS
        self._agent = None
        self._hero = None
        self._yielding = 0
        self._stopped = 0
        self._commit = False
        self._patient = False
        self._near_junction = False
        self._start = None
        self._steps = 0
        self._why = ''
        self._log = open(os.environ['LB_DEMO_LOG'], 'w') if os.environ.get('LB_DEMO_LOG') else None

    def sensors(self):
        return [{'type': 'sensor.speedometer', 'reading_frequency': 20, 'id': 'speed'}]

    def _route_ahead(self):
        pts, last, dist = [], self._hero.get_location(), 0.0
        for wp, _ in list(self._agent.get_local_planner().get_plan())[:60]:
            loc = wp.transform.location
            dist += loc.distance(last)
            last = loc
            f = wp.transform.get_forward_vector()
            pts.append((loc.x, loc.y, dist, f.x, f.y))
            if dist > AHEAD:
                break
        return pts

    def _shoulder_check(self):
        """Pulling out of a parking spot: wait while a moving car is beside or just behind us."""
        ego_tf = self._hero.get_transform()
        if ego_tf.location.distance(self._start) > PULL_OUT:
            return False
        fwd, right = ego_tf.get_forward_vector(), ego_tf.get_right_vector()
        for v in SimulationData.get_world().get_actors().filter('vehicle.*'):
            if v.id == self._hero.id or v.get_velocity().length() < 1.0:
                continue
            d = v.get_location() - ego_tf.location
            lon, lat = d.x * fwd.x + d.y * fwd.y, d.x * right.x + d.y * right.y
            if -15.0 < lon < 5.0 and abs(lat) < 5.0:
                self._why = 'shoulder check: %s %d' % (v.type_id, v.id)
                return True
        return False

    def _side_guard(self):
        """A car alongside (or coming up from behind) that drifts into our lane: brake, let it in ahead."""
        ego_tf = self._hero.get_transform()
        fwd, right = ego_tf.get_forward_vector(), ego_tf.get_right_vector()
        for v in SimulationData.get_world().get_actors().filter('vehicle.*'):
            if v.id == self._hero.id:
                continue
            d = v.get_location() - ego_tf.location
            lon, lat = d.x * fwd.x + d.y * fwd.y, d.x * right.x + d.y * right.y
            if not (-20.0 < lon < 6.0 and 1.2 < abs(lat) < 5.0):
                continue
            vel = v.get_velocity()
            toward = -(vel.x * right.x + vel.y * right.y) * (1 if lat > 0 else -1)   # m/s toward our centre line
            if toward > 0.3 and abs(lat) - 1.5 * toward < 2.3:
                self._why = 'side guard: %s %d drifting in (lat %.1f m, %.1f m/s)' % (v.type_id, v.id, lat, toward)
                return True
        return False

    def _car_right_ahead(self):
        """Any vehicle up to 12 m straight ahead in our lane (a queue): never override BasicAgent then."""
        ego_tf = self._hero.get_transform()
        fwd, right = ego_tf.get_forward_vector(), ego_tf.get_right_vector()
        for v in SimulationData.get_world().get_actors().filter('vehicle.*'):
            if v.id == self._hero.id:
                continue
            d = v.get_location() - ego_tf.location
            lon, lat = d.x * fwd.x + d.y * fwd.y, d.x * right.x + d.y * right.y
            if 0.0 < lon < 12.0 and abs(lat) < 1.8:
                return True
        return False

    def _must_yield(self):
        world = SimulationData.get_world()
        ego_tf = self._hero.get_transform()
        if self._stopped >= PATIENCE:
            self._patient = True          # stays on until we are through the junction
        horizon = 0.8 if (self._patient or self._commit) else HORIZON
        ego_v = max(self._hero.get_velocity().length(), 3.0)
        fwd = ego_tf.get_forward_vector()
        wmap = SimulationData.get_map()
        near_junction = any(wmap.get_waypoint(carla.Location(x, y, ego_tf.location.z)).is_junction
                            for x, y, d, _, _ in self._route_ahead() if d < 20.0)
        self._near_junction = near_junction
        if not near_junction:
            self._patient = False
            return False                                   # BasicAgent's own lane check is enough
        route = self._route_ahead()
        if not route:
            return False
        for v in world.get_actors().filter('vehicle.*'):
            if v.id == self._hero.id:
                continue
            loc = v.get_location()
            dx, dy = loc.x - ego_tf.location.x, loc.y - ego_tf.location.y
            if math.hypot(dx, dy) > RANGE or dx * fwd.x + dy * fwd.y < -2.0:
                continue                                   # far away or behind us
            vel = v.get_velocity()
            if vel.length() < 0.5:
                continue                                   # parked/stopped: BasicAgent handles those on our lane
            if (vel.x * fwd.x + vel.y * fwd.y) / vel.length() > 0.87:
                continue                                   # travelling our way: a lead car, BasicAgent follows it
            t = 0.0
            while t <= horizon:
                px, py = loc.x + vel.x * t, loc.y + vel.y * t
                for rx, ry, rd, fx, fy in route:
                    if (vel.x * fx + vel.y * fy) / vel.length() > 0.87:
                        continue      # it drives along our route there (e.g. the lane we turn into): a lead car
                    # it reaches this route point within the time we would need to clear it
                    if math.hypot(px - rx, py - ry) < NEAR and t <= rd / ego_v + 0.5:
                        self._why = 'yield to %s %d at %.0f m, %.1f m/s, meets route %.0f m ahead in %.1f s' % (
                            v.type_id, v.id, math.hypot(dx, dy), vel.length(), rd, t)
                        return True
                t += DT
        return False

    def run_step(self, input_data, timestamp):
        if self._agent is None:
            for actor in SimulationData.get_world().get_actors().filter('vehicle.*'):
                if actor.attributes.get('role_name') == 'hero':
                    self._hero = actor
            if self._hero is None:
                return carla.VehicleControl()
            self._agent = BasicAgent(self._hero, float(os.environ.get('LB_DEMO_SPEED', 30)))
            wmap = SimulationData.get_map()
            self._agent.set_global_plan([(wmap.get_waypoint(t.location), o)
                                         for t, o in SimulationData.get_ego_route()])
            self._start = self._hero.get_location()
            return carla.VehicleControl()
        control = self._agent.run_step()
        self._why = 'basic agent' if control.brake > 0 else ''
        self._stopped = self._stopped + 1 if self._hero.get_velocity().length() < 0.5 else 0
        if self._shoulder_check() or self._side_guard() or self._must_yield():
            self._yielding += 1
            control = carla.VehicleControl(throttle=0.0, brake=1.0, steer=control.steer)
        else:
            self._yielding = 0
            if not self._near_junction:
                self._commit = False
            elif (self._commit or (self._patient and control.brake > 0)) and not self._car_right_ahead():
                # waited long enough and nothing reaches our path within 0.8 s: take the gap even
                # though BasicAgent's junction check still sees the flow (traffic lights still apply)
                self._commit = True
                self._agent.ignore_vehicles(True)
                control = self._agent.run_step()
                self._agent.ignore_vehicles(False)
                self._why = 'taking the gap' if control.brake == 0 else 'basic agent (light?)'
        self._steps += 1
        if self._log and self._steps % 20 == 0 and self._why:
            self._log.write('%.1f [stopped %d, v %.2f] %s\n' % (timestamp, self._stopped, self._hero.get_velocity().length(), self._why))
            self._log.flush()
        return control

    def destroy(self):
        self._agent = None
