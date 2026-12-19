import unittest

from journey_engine import Journey, SECTORS, DIFFICULTIES, CELL_DEPTH
from journey_progression import STAGE_DISTANCES, STAGE_COUNT, TURN_LIMITS, stage_at


class ProgressionTests(unittest.TestCase):
    def test_exact_stage_boundaries_and_cap(self):
        for i,distance in enumerate(STAGE_DISTANCES,1):
            self.assertEqual(stage_at(distance),i)
            if i>1:
                self.assertEqual(stage_at(distance-.001),i-1)
        self.assertEqual(stage_at(100000),STAGE_COUNT)

    def test_every_profile_grows_monotonically(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                e=Journey(sector,difficulty,seed=1)
                chances=[e.turn_chance_at(z) for z in STAGE_DISTANCES]
                self.assertTrue(all(a < b for a,b in zip(chances,chances[1:])))
                self.assertAlmostEqual(chances[-1],TURN_LIMITS[difficulty])
                self.assertEqual(e.turn_chance_at(10000),chances[-1])

    def test_seed_independent_of_lookahead_and_player_position(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                a=Journey(sector,difficulty,seed=14)
                b=Journey(sector,difficulty,seed=14)
                all_rows=a.visible_rows(0,1800)
                for distance in range(0,1801,12):
                    b.distance=distance
                    b._extend(distance)
                self.assertEqual(all_rows,b.visible_rows(0,1800))

    def test_no_consecutive_turns_at_high_stages(self):
        for sector in SECTORS:
            for difficulty in DIFFICULTIES:
                rows=Journey(sector,difficulty,seed=5).visible_rows(0,3000)
                self.assertTrue(all(a.entry==a.exit or b.entry==b.exit
                                    for a,b in zip(rows,rows[1:])))

    def test_later_stages_increase_measured_turn_density(self):
        for difficulty in DIFFICULTIES:
            early=late=0
            for seed in range(100):
                rows=Journey(SECTORS[0],difficulty,seed=seed).visible_rows(0,1900)
                early+=sum(row.entry!=row.exit for row in rows
                           if 3<=row.index<20)
                late+=sum(row.entry!=row.exit for row in rows
                          if 170<=row.index<187)
            self.assertGreater(late,early)

    def test_stage_resets_on_restart(self):
        e=Journey()
        e.distance=STAGE_DISTANCES[-1]
        self.assertEqual(e.stage,STAGE_COUNT)
        e.start()
        self.assertEqual(e.stage,1)
