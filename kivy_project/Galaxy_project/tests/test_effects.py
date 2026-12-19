import unittest

from journey_effects import (FlightEffects, CRASH_DURATION, MAX_FLOW, MAX_SPARKS,
                             flow_streaks, exhaust_sparks, crash_sparks, speed_ratio)


class EffectsTests(unittest.TestCase):
    def test_seeded_particle_geometry(self):
        for distance in (0,100,10000):
            streaks=list(flow_streaks(distance,.8))
            self.assertEqual(streaks,list(flow_streaks(distance,.8)))
            self.assertEqual(len(streaks),MAX_FLOW)
            self.assertTrue(all(0<=p.x<=1 and 0<=p.y<=1 and abs(p.x-.5)>=.23
                                and 0<=p.alpha<=1 for p in streaks))
        self.assertNotEqual(list(flow_streaks(0,.8)),list(flow_streaks(1,.8)))

    def test_bounded_exhaust(self):
        for time in (0,1,100000):
            particles=list(exhaust_sparks(time,1.,1.))
            self.assertEqual(len(particles),18)
            self.assertTrue(all(-1<=p.x<=1 and -2.01<=p.y<0 and 0<=p.alpha<=1
                                for p in particles))

    def test_notifications_once_priority_and_fade(self):
        fx=FlightEffects()
        self.assertIsNone(fx.observe(1,0,1.))
        self.assertEqual(fx.observe(1,1,2.),"turn")
        self.assertEqual(fx.turn_delta,1)
        self.assertGreater(fx.turn_opacity(),0)
        self.assertIsNone(fx.observe(1,1,2.1))
        self.assertEqual(fx.observe(2,2,3.),"stage")
        self.assertEqual(fx.stage_opacity(),1)
        self.assertIsNone(fx.observe(2,2,6.))
        self.assertEqual(fx.stage_opacity(),0)
        self.assertEqual(fx.turn_opacity(),0)
        fx.reset()
        self.assertEqual((fx.last_stage,fx.last_turns),(1,0))
        self.assertIsNone(fx.crash_age)

    def test_crash_burst_finite(self):
        fx=FlightEffects()
        self.assertFalse(fx.advance_crash(.1))
        fx.start_crash()
        for _ in range(20):
            fx.advance_crash(.1)
        self.assertEqual(fx.crash_age,CRASH_DURATION)
        self.assertFalse(fx.advance_crash(1))
        self.assertEqual(len(list(crash_sparks(.2))),MAX_SPARKS)
        self.assertTrue(all(p.alpha==0 for p in crash_sparks(CRASH_DURATION)))

    def test_speed_ratio(self):
        self.assertEqual(speed_ratio(12,10),1)
        self.assertEqual(speed_ratio(-1,10),0)
        self.assertEqual(speed_ratio(5,10),.5)
        self.assertEqual(speed_ratio(5,0),0)
