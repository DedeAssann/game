import unittest

from journey_art import BACKGROUND_FILES, background_path, cover_tex_coords, contain_rect
from journey_engine import SECTORS


class ArtworkTests(unittest.TestCase):
    def test_all_sectors_have_assets(self):
        self.assertEqual(set(BACKGROUND_FILES), {sector.name for sector in SECTORS})
        for sector in SECTORS:
            path = background_path(sector.name)
            self.assertTrue(path.is_file(), path)
            self.assertEqual(path.read_bytes()[:2], b'\xff\xd8')

    def test_equal_aspect_ratio(self):
        self.assertEqual(cover_tex_coords((1600, 900), (800, 450)),
                         (0, 0, 1, 0, 1, 1, 0, 1))

    def test_narrow_view_crops_horizontal(self):
        self.assertEqual(cover_tex_coords((200, 100), (100, 100)),
                         (.25, 0, .75, 0, .75, 1, .25, 1))

    def test_wide_view_crops_vertical_preserving_flipped_uvs(self):
        self.assertEqual(cover_tex_coords((100, 100), (200, 100),
                                         (0, 1, 1, 1, 1, 0, 0, 0)),
                         (0, .75, 1, .75, 1, .25, 0, .25))

    def test_empty_dimensions(self):
        self.assertEqual(cover_tex_coords((100, 100), (0, 0)),
                         (0, 0, 1, 0, 1, 1, 0, 1))


    def test_contain_preserves_full_landscape(self):
        self.assertEqual(contain_rect((1600,900),(0,0),(800,800)),
                         ((0.,175.),(800.,450.)))
        self.assertEqual(contain_rect((1600,900),(10,20),(2000,450)),
                         ((610.,20.),(800.,450.)))

    def test_contain_zero_area(self):
        self.assertEqual(contain_rect((1600,900),(10,20),(0,0)),
                         ((10,20),(0.,0.)))
