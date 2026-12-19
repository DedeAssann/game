import unittest

from journey_engine import Journey, State, STEP, CELL_DEPTH
from journey_score import RunResult, RunScore, TURN_BONUS


class ScoreTests(unittest.TestCase):
    def test_formula_and_units(self):
        score = RunScore()
        score.advance(12.345, 3.2, 1)
        self.assertEqual(score.result, RunResult(123,1,3200))
        self.assertEqual(score.result.score,123+TURN_BONUS)
        self.assertEqual(score.result.distance,12.3)

    def test_distance_points_only_before_first_turn(self):
        e=Journey(seed=2)
        e.start()
        e.advance(.25)
        self.assertEqual(e.score,int(e.distance*10))
        self.assertEqual(e.result.turns,0)

    def test_turn_awarded_once_on_successful_exit(self):
        e=Journey(seed=2)
        e.start()
        turn=next(row for row in e.visible_rows(0,200) if row.entry!=row.exit)
        exit_z=(turn.index+1)*CELL_DEPTH
        while e.distance < exit_z:
            target=e.path_x(e.distance+e.speed*.09)
            e.advance(STEP,max(-1,min(1,12*(target-e.x)/e.lateral_limit)))
            self.assertIs(e.state,State.RUNNING)
            self.assertEqual(e.result.turns,int(e.distance>=exit_z))
        for _ in range(10):
            e.advance(STEP,0)
        self.assertEqual(e.result.turns,1)
        self.assertEqual(e.score,int(e.distance*10)+TURN_BONUS)

    def test_failed_turn_exit_no_bonus(self):
        e=Journey(seed=2)
        e.start()
        turn=next(row for row in e.visible_rows(0,200) if row.entry!=row.exit)
        e.distance=(turn.index+1)*CELL_DEPTH-.001
        e.x=e.lane_center(turn.entry)
        e.run_score.advance(e.distance,e.elapsed,0)
        before=e.result
        e.advance(STEP,0)
        self.assertIs(e.state,State.OVER)
        self.assertEqual(e.result,before)

    def test_pause_crash_and_restart(self):
        e=Journey(seed=2)
        e.start();e.advance(.25)
        before=e.result
        e.pause();e.advance(.25)
        self.assertEqual(e.result,before)
        e.resume()
        e.x=999
        e.advance(STEP)
        self.assertIs(e.state,State.OVER)
        self.assertEqual(e.result,before)
        e.advance(.25)
        self.assertEqual(e.result,before)
        e.start()
        self.assertEqual(e.result,RunResult(0,0,0))
