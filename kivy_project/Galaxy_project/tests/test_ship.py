"""Presentation geometry invariants; no OpenGL context needed."""
import unittest
from math import hypot

from journey_ship import VEGA, VEGA_NOZZLES, SHIPS, ShipPose, plume_vertices


class VegaTests(unittest.TestCase):
    def test_selected_model(self):
        self.assertIs(VEGA, SHIPS[1])
        self.assertEqual(VEGA.name, "B — VEGA")

    def test_pose_keeps_origin_and_tilts_with_steering(self):
        for bank in (-1,-.5,0,.5,1):
            pose=ShipPose(600,72,30,bank)
            self.assertEqual(pose.point(0,0),(600,72))
            nose=pose.point(0,.98)
            self.assertAlmostEqual(hypot(nose[0]-600,nose[1]-72),29.4)
            self.assertAlmostEqual(pose.point(0,1)[0]-600,
                                   -(ShipPose(600,72,30,-bank).point(0,1)[0]-600))
            if bank:
                self.assertGreater((nose[0]-600)*bank, 0)
        self.assertEqual(ShipPose(0,0,1).point(.5,.2),(.5,.2))

    def test_twin_exhausts_follow_same_pose(self):
        for bank in (-1,0,1):
            pose=ShipPose(0,0,1,bank)
            for nozzle in VEGA_NOZZLES:
                vertices=plume_vertices(nozzle,.13,.8)
                left,right,tip=map(lambda p:pose.point(*p),vertices)
                base=pose.point(*nozzle)
                self.assertAlmostEqual((left[0]+right[0])/2,base[0])
                self.assertAlmostEqual((left[1]+right[1])/2,base[1])
                self.assertAlmostEqual(hypot(tip[0]-base[0],tip[1]-base[1]),.8)
        self.assertEqual(VEGA_NOZZLES[0][0],-VEGA_NOZZLES[1][0])
        self.assertEqual(VEGA_NOZZLES[0][1],VEGA_NOZZLES[1][1])
