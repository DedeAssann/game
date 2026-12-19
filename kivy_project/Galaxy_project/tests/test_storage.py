from pathlib import Path
import json
import tempfile
import unittest

from journey_score import RunResult, SCORE_VERSION
from journey_storage import SaveData


def run(points, turns=0, duration=1000):
    return RunResult(points, turns, duration)


class StorageTests(unittest.TestCase):
    def test_first_start_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"new"/"save.json"
            data=SaveData(path)
            self.assertEqual(data.best("Joven","Expert"),0)
            self.assertTrue(data.record_run("Joven","Expert",run(22,1)))
            self.assertFalse(data.record_run("Joven","Expert",run(40)))
            self.assertTrue(data.record_run("Galaxy","Expert",run(11)))
            self.assertTrue(data.record_run("Joven","Beginner",run(100)))
            data.data["volume"]=.3
            self.assertTrue(data.save())
            data=SaveData(path)
            self.assertEqual(data.best("Joven","Expert"),42)
            self.assertEqual(data.leaderboard("Joven","Expert"),(run(22,1),run(40)))
            self.assertEqual(data.best("Galaxy","Expert"),11)
            self.assertEqual(data.best("Joven","Beginner"),100)
            self.assertEqual(data.data["volume"],.3)

    def test_top_five_and_ties(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"save.json"
            data=SaveData(path)
            for score in (10,30,20,50,40,60,45,5):
                data.record_run("Joven","Expert",run(score))
            self.assertFalse(data.record_run("Joven","Expert",run(60,0,2000)))
            self.assertFalse(data.record_run("Joven","Expert",run(0)))
            self.assertFalse(data.record_run("Joven","Expert",run(-1)))
            board=SaveData(path).leaderboard("Joven","Expert")
            self.assertEqual([r.score for r in board],[60,60,50,45,40])
            self.assertEqual([r.duration_ms for r in board[:2]],[1000,2000])

    def test_preserve_legacy_records_and_other_seasons(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"save.json"
            legacy={"Joven|Expert":7000}
            previous={"anything":[{"score":12}]}
            path.write_text(json.dumps({"records":legacy,
                                        "leaderboards":{"past-season":previous}}))
            data=SaveData(path)
            self.assertEqual(data.legacy_best("Joven","Expert"),7000)
            self.assertEqual(data.best("Joven","Expert"),0)
            self.assertTrue(data.record_run("Joven","Expert",run(25)))
            data=SaveData(path)
            self.assertEqual(data.best("Joven","Expert"),25)
            self.assertEqual(data.data["records"],legacy)
            self.assertEqual(data.data["leaderboards"]["past-season"],previous)
            self.assertTrue(data.reset_current_records())
            data=SaveData(path)
            self.assertEqual(data.best("Joven","Expert"),0)
            self.assertEqual(data.data["records"],legacy)
            self.assertEqual(data.data["leaderboards"]["past-season"],previous)

    def test_corrupt_and_invalid_data(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"save.json"
            path.write_text("{ broken")
            data=SaveData(path)
            self.assertIsNotNone(data.error)
            self.assertEqual(data.data["difficulty"],"Intermediate")
            path.write_text(json.dumps({"music":17,"volume":3,"records":{"bad":-4,"good":7},
                                       "difficulty":"none","leaderboards":{SCORE_VERSION: {
                                           "Joven|Expert":[None, {"distance_points":-2,"turns":0,"duration_ms":0},
                                                           {"distance_points":True,"turns":0,"duration_ms":0},
                                                           {"distance_points":30,"turns":1,"duration_ms":100},
                                                           {"distance_points":80,"turns":0,"duration_ms":200}]}}}))
            data=SaveData(path)
            self.assertTrue(data.data["music"])
            self.assertEqual(data.data["volume"],.55)
            self.assertEqual(data.data["records"],{"good":7})
            self.assertEqual([r.score for r in data.leaderboard("Joven","Expert")],[80,50])

    def test_unwritable_save_keeps_session(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"file"
            path.write_text("not a folder")
            data=SaveData(path/"save.json")
            self.assertTrue(data.record_run("Joven","Expert",run(123)))
            self.assertEqual(data.best("Joven","Expert"),123)
            self.assertIsNotNone(data.error)
