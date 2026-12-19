import unittest
from journey_release import verify_assets
from journey_theme import button_palette, sector_ui_accent, CONTROL, PRIMARY, TEXT, RECORD, DANGER
from journey_engine import SECTORS


class ReleaseTests(unittest.TestCase):
    def test_asset_manifest(self):
        verify_assets()

    def test_theme_roles(self):
        self.assertEqual(button_palette("secondary")[0],CONTROL)
        self.assertEqual(button_palette("primary")[0],PRIMARY)
        self.assertEqual(button_palette("secondary")[2],TEXT)
        self.assertEqual(button_palette("danger")[2],DANGER)
        for sector in SECTORS:
            accent=sector_ui_accent(sector.accent)
            self.assertTrue(all(0<=v<=1 for v in accent))
        self.assertNotEqual(RECORD,DANGER)
