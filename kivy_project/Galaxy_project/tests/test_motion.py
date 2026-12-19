import math
import unittest

from journey_engine import Journey, State, SECTORS, DIFFICULTIES, STEP
from journey_motion import (
    FLIGHT_PROFILES, LATERAL_ACCELERATION, LATERAL_BRAKING,
    forward_speed, lateral_speed_limit, lateral_step,
)


class MotionTests(unittest.TestCase):
    def test_forward_ramp_all_profiles(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                e = Journey(sector, difficulty)
                initial, limit = e.speed, e.cruise_speed
                self.assertLess(initial, limit)
                tau = FLIGHT_PROFILES[difficulty].ramp_seconds
                values = [forward_speed(t, initial, limit, tau)
                          for t in (0, 1, 10, 30, 60, 120, 400)]
                self.assertAlmostEqual(values[0], initial)
                self.assertTrue(all(a < b <= limit for a, b in zip(values, values[1:])))
                self.assertAlmostEqual(values[-1], limit, delta=.001)

    def test_lateral_acceleration_and_braking_limits(self):
        speed = 15.0
        limit = lateral_speed_limit(speed)
        v = 0.
        for _ in range(120):
            nxt = lateral_step(v, 1., speed, STEP)
            self.assertLessEqual(nxt-v, LATERAL_ACCELERATION*STEP+1e-10)
            v = nxt
        self.assertAlmostEqual(v, limit)
        displacement = 0.
        for _ in range(120):
            nxt = lateral_step(v, 0., speed, STEP)
            self.assertGreaterEqual(nxt, 0.)
            self.assertLessEqual(v-nxt, LATERAL_BRAKING*STEP+1e-10)
            displacement += (v+nxt)*STEP/2
            v = nxt
        self.assertEqual(v, 0.)
        self.assertLess(displacement, .25)

    def test_reversal_is_continuous(self):
        speed = 10.
        v = lateral_speed_limit(speed)
        nxt = lateral_step(v, -1., speed, STEP)
        self.assertGreater(nxt, 0.)
        self.assertLess(nxt, v)
        for _ in range(120):
            v = lateral_step(v, -1., speed, STEP)
        self.assertAlmostEqual(v, -lateral_speed_limit(speed))

    def test_release_stops_and_restart_clears_momentum(self):
        e = Journey(seed=7)
        e.start()
        e.advance(.06, 1)
        self.assertGreater(e.x, 0.)
        self.assertGreater(e.bank, 0.)
        e.advance(.2, 0)
        self.assertEqual(e.lateral_velocity, 0.)
        self.assertEqual(e.bank, 0.)
        x = e.x
        e.advance(.1)
        self.assertAlmostEqual(e.x, x)
        e.advance(.05, -1)
        e.start()
        self.assertEqual((e.x,e.lateral_velocity,e.elapsed,e.bank),(0.,0.,0.,0.))

    def test_pause_freezes_motion_and_speed(self):
        e = Journey(seed=7)
        e.start()
        e.advance(.06, 1)
        snapshot = (e.distance,e.x,e.speed,e.lateral_velocity,e.elapsed)
        e.pause()
        e.advance(.25, -1)
        self.assertEqual(snapshot,(e.distance,e.x,e.speed,e.lateral_velocity,e.elapsed))
        e.resume()
        e.advance(.1)
        self.assertEqual(e.lateral_velocity, 0.)
        self.assertGreater(e.speed,snapshot[2])

    def test_lateral_motion_frame_independent(self):
        a,b = Journey(seed=3),Journey(seed=3)
        a.start(); b.start()
        for steer in (1,0,-1,0):
            for _ in range(3):
                a.advance(1/30,steer)
            for _ in range(12):
                b.advance(1/120,steer)
        self.assertEqual(a.state,State.RUNNING)
        self.assertEqual(b.state,State.RUNNING)
        for x,y in zip((a.x,a.distance,a.speed,a.lateral_velocity),
                       (b.x,b.distance,b.speed,b.lateral_velocity)):
            self.assertAlmostEqual(x,y,places=9)

    def test_invalid_steering_neutral(self):
        e = Journey()
        e.start()
        for invalid in (math.nan, math.inf, -math.inf):
            e.advance(.1,invalid)
            self.assertEqual(e.x,0.)

    def test_cruise_route_followable_with_digital_controls(self):
        # Stress the fastest operating point, with only left/right/release
        # and a 20 Hz test pilot. This is not a human playability benchmark.
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                for seed in (15,42,99):
                    with self.subTest(sector=sector.name,difficulty=difficulty,seed=seed):
                        e = Journey(sector,difficulty,seed=seed)
                        e.start()
                        e.elapsed = 400.
                        for _ in range(2400):
                            target = e.path_x(e.distance+e.speed*.07)
                            stop = e.x + e.lateral_velocity*abs(e.lateral_velocity)/(2*LATERAL_BRAKING)
                            error = target-stop
                            steer = 1 if error>.06 else -1 if error<-.06 else 0
                            e.advance(1/20,steer)
                            self.assertIs(e.state,State.RUNNING)
                        self.assertEqual(e.stage,5)
