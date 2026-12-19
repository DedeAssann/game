import math
import unittest
from journey_engine import Journey, State, SECTORS, DIFFICULTIES, CELL_WIDTH, CELL_DEPTH, MAX_LANE, cell_world_bounds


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
                for _ in range(12000):
                    # Test pilot tracks the guide with look-ahead and proportional position feedback.
                    target=engine.path_x(engine.distance + engine.speed*.09)
                    desired=12*(target-engine.x)
                    steer=max(-1,min(1,desired/engine.lateral_limit))
                    engine.advance(1/120,steer)
                    self.assertEqual(engine.state,State.RUNNING, (sector.name,difficulty))
                self.assertLess(len(engine._rows),18)
                self.assertGreater(engine.score,600)

    def test_difficulty_and_sector_effects(self):
        easy=Journey(SECTORS[0],"Beginner")
        hard=Journey(SECTORS[0],"Expert")
        self.assertEqual(easy.half_width,hard.half_width)
        self.assertLess(easy.turn_chance,hard.turn_chance)
        self.assertLess(easy.speed,hard.speed)
        self.assertNotEqual(Journey(SECTORS[1]).speed,Journey(SECTORS[0]).speed)

    def test_grid_cells_four_connected(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                engine = Journey(sector, difficulty, seed=55)
                rows = engine.visible_rows(0, 1200)
                self.assertTrue(any(r.entry != r.exit for r in rows))
                for row in rows:
                    self.assertLessEqual(abs(row.entry-row.exit), 1)
                    self.assertEqual(len(row.columns), 1 if row.entry == row.exit else 2)
                    self.assertEqual(list(row.columns),
                                     list(range(min(row.entry,row.exit),max(row.entry,row.exit)+1)))
                    self.assertTrue(all(-MAX_LANE <= col <= MAX_LANE for col in row.columns))
                    for col in row.columns:
                        x0,z0,x1,z1 = cell_world_bounds(col,row.index)
                        self.assertAlmostEqual(x1-x0,CELL_WIDTH)
                        self.assertEqual(z1-z0,CELL_DEPTH)
                        self.assertTrue(engine.on_track((x0+x1)/2,(z0+z1)/2))
                for a,b in zip(rows,rows[1:]):
                    self.assertEqual(b.index,a.index+1)
                    self.assertEqual(a.exit,b.entry)
                    self.assertTrue(set(a.columns)&set(b.columns))

    def test_single_tile_corridor_all_difficulties(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                for seed in range(10):
                    engine = Journey(sector, difficulty, seed=seed)
                    self.assertEqual(engine.x, 0)
                    self.assertEqual(engine.corridor_tiles, 1)
                    self.assertEqual(engine.half_width, CELL_WIDTH / 2)
                    rows = engine.visible_rows(0, 1800)
                    for row in rows:
                        self.assertEqual(len(row.columns), 1 + abs(row.exit-row.entry))
                        if row.entry == row.exit:
                            z = (row.index + .5) * CELL_DEPTH
                            center = engine.lane_center(row.entry)
                            self.assertTrue(engine.on_track(center,z))
                            self.assertFalse(engine.on_track(center-CELL_WIDTH,z))
                            self.assertFalse(engine.on_track(center+CELL_WIDTH,z))

    def test_collision_matches_tile_union_at_turn(self):
        engine=Journey(seed=2)
        turn=next(r for r in engine.visible_rows(0,500) if r.entry!=r.exit)
        z=(turn.index+.5)*CELL_DEPTH
        lo,_,_,_=cell_world_bounds(min(turn.columns),turn.index)
        _,_,hi,_=cell_world_bounds(max(turn.columns),turn.index)
        self.assertTrue(engine.on_track(lo,z))
        self.assertTrue(engine.on_track(hi,z))
        self.assertFalse(engine.on_track(lo-.001,z))
        self.assertFalse(engine.on_track(hi+.001,z))

    def test_invalid_dt(self):
        engine=Journey()
        engine.start()
        for dt in (0,-1,math.inf,math.nan):
            engine.advance(dt)
        self.assertEqual(engine.distance,0)
        engine.advance(1000)
        self.assertLess(engine.elapsed,.26)
