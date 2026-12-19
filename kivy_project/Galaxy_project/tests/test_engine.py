import math
import unittest
from journey_engine import Journey, State, SECTORS, DIFFICULTIES


class EngineTests(unittest.TestCase):
    def test_seed_deterministic(self):
        a,b = Journey(seed=17),Journey(seed=17)
        self.assertEqual([a.path_x(i) for i in range(250)],
                         [b.path_x(i) for i in range(250)])

    def test_frame_rate_independent(self):
        a,b = Journey(seed=3),Journey(seed=3)
        a.start(); b.start()
        for _ in range(60):
            a.advance(1/30)
        for _ in range(288):
            b.advance(1/144)
        self.assertAlmostEqual(a.distance,b.distance,places=8)
        self.assertEqual(a.score,b.score)

    def test_pause_resume_and_restart(self):
        engine=Journey(seed=6)
        engine.start(); engine.advance(.1)
        before=engine.distance
        engine.pause(); engine.advance(.2, 1)
        self.assertEqual(engine.distance, before)
        self.assertEqual(engine.state, State.PAUSED)
        engine.resume(); engine.advance(.1)
        self.assertGreater(engine.distance,before)
        engine.start()
        self.assertEqual((engine.score,engine.x,engine.state),(0,0,State.RUNNING))

    def test_collision_and_terminal_state(self):
        engine=Journey(seed=1)
        engine.start()
        for _ in range(120):
            engine.advance(1/120, 1)
        self.assertEqual(engine.state,State.OVER)
        score=engine.score
        engine.advance(.2)
        self.assertEqual(engine.score,score)

    def test_all_sectors_followable(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                engine=Journey(sector,difficulty,seed=15)
                engine.start()
                for _ in range(3600):
                    target=engine.path_x(engine.distance + engine.speed/120)
                    steer=max(-1,min(1,(target-engine.x)*120/3.8))
                    engine.advance(1/120,steer)
                    self.assertEqual(engine.state,State.RUNNING, (sector.name,difficulty))
                self.assertLess(len(engine._nodes),20)
                self.assertGreater(engine.score,600)

    def test_difficulty_and_sector_effects(self):
        easy=Journey(SECTORS[0],"Beginner")
        hard=Journey(SECTORS[0],"Expert")
        self.assertGreater(easy.half_width,hard.half_width)
        self.assertLess(easy.speed,hard.speed)
        self.assertNotEqual(Journey(SECTORS[1]).speed,Journey(SECTORS[0]).speed)

    def test_invalid_dt(self):
        engine=Journey()
        engine.start()
        for dt in (0,-1,math.inf,math.nan):
            engine.advance(dt)
        self.assertEqual(engine.distance,0)
        engine.advance(1000)
        self.assertLess(engine.elapsed,.26)
