import json
from pathlib import Path
import tempfile
import unittest

from journey_countdown import Countdown
from journey_profile import achievements
from journey_score import RunResult
from journey_ship import SHIPS
from journey_storage import SaveData


class FinalPolishTests(unittest.TestCase):
    def test_countdown_has_no_excess_time(self):
        c=Countdown()
        c.start()
        self.assertEqual(c.text,"3")
        for _ in range(4):
            self.assertFalse(c.update(.25))
        self.assertEqual(c.text,"2")
        for _ in range(7):
            self.assertFalse(c.update(.25))
        self.assertTrue(c.update(12))
        self.assertEqual(c.text,"GO")
        self.assertFalse(c.waiting)
        for _ in range(3):
            c.update(.25)
        self.assertEqual(c.text,"")
        c.start()
        self.assertTrue(c.waiting)

    def test_profile_counts_runs_below_top_five_and_survives_reset(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"save.json"
            data=SaveData(path)
            for i in range(6,0,-1):
                data.record_run("Joven","Expert",RunResult(i*100,i,1000))
            data=SaveData(path)
            p=data.data["profile"]
            self.assertEqual(p["flights"],6)
            self.assertEqual(p["distance_points"],2100)
            self.assertEqual(p["turns"],21)
            self.assertEqual(p["duration_ms"],6000)
            self.assertEqual(p["best_score"],720)
            self.assertEqual(p["longest_distance_points"],600)
            self.assertEqual(len(data.leaderboard("Joven","Expert")),5)
            data.reset_current_records()
            self.assertEqual(SaveData(path).data["profile"],p)
            self.assertEqual(achievements(p)[0][1],6)

    def test_legacy_and_invalid_profile(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"save.json"
            path.write_text(json.dumps({"profile":{"flights":True,"turns":-1},
                                        "reduced_effects":"yes"}))
            data=SaveData(path)
            self.assertEqual(data.data["profile"]["flights"],0)
            self.assertEqual(data.data["profile"]["turns"],0)
            self.assertFalse(data.data["reduced_effects"])
            data.data["reduced_effects"]=True
            data.save()
            self.assertTrue(SaveData(path).data["reduced_effects"])

    def test_ship_panels_have_legal_geometry(self):
        self.assertEqual(len({ship.name for ship in SHIPS}),4)
        for ship in SHIPS:
            for _,points in ship.panels:
                self.assertIn(len(points),(3,4))
                self.assertTrue(all(-1.1<=x<=1.1 and -.6<=y<=1 for x,y in points))
