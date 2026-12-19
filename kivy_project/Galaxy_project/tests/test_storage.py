from pathlib import Path
import tempfile
import unittest
from journey_storage import SaveData


class StorageTests(unittest.TestCase):
    def test_first_start_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"new"/"save.json"
            data=SaveData(path)
            self.assertEqual(data.best("Joven","Expert"),0)
            self.assertTrue(data.record("Joven","Expert",42))
            self.assertFalse(data.record("Joven","Expert",40))
            self.assertTrue(data.record("Galaxy","Expert",11))
            self.assertTrue(data.record("Joven","Beginner",100))
            data.data["volume"]=.3
            self.assertTrue(data.save())
            data=SaveData(path)
            self.assertEqual(data.best("Joven","Expert"),42)
            self.assertEqual(data.best("Galaxy","Expert"),11)
            self.assertEqual(data.best("Joven","Beginner"),100)
            self.assertEqual(data.data["volume"],.3)

    def test_corrupt_and_invalid_data(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"save.json"
            path.write_text("{ broken")
            data=SaveData(path)
            self.assertIsNotNone(data.error)
            self.assertEqual(data.data["difficulty"],"Intermediate")
            path.write_text('{"music":17,"volume":3,"records":{"bad":-4,"good":7},"difficulty":"none"}')
            data=SaveData(path)
            self.assertTrue(data.data["music"])
            self.assertEqual(data.data["volume"],.55)
            self.assertEqual(data.data["records"],{"good":7})

    def test_unwritable_save_keeps_session(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"file"
            path.write_text("not a folder")
            data=SaveData(path/"save.json")
            self.assertTrue(data.record("Joven","Expert",123))
            self.assertEqual(data.best("Joven","Expert"),123)
            self.assertIsNotNone(data.error)
