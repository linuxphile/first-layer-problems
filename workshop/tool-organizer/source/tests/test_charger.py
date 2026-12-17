import unittest

from organizer import geo
from organizer.params import Params
from organizer.parts import make_charger_plate
from tests.helpers import MeshAssertions, report

P = Params()
CY, CZ = P.charger_center
Y0, Y1 = CY - 60, CY + 60
FACE = P.charger_boss_h + P.charger_t  # 25
HOLES = [(50, 75), (150, 75), (50, 175), (150, 175)]
TRACK_ZS = [CZ - 30, CZ, CZ + 30]


class TestCharger(MeshAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.c = make_charger_plate(P)

    def test_closed_solid(self):
        r = report(self.c)
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)

    def test_envelope(self):
        self.assertSize(self.c, (25, 120, 120))
        lo, _hi = report(self.c)["bbox"]
        self.assertAlmostEqual(lo[0], 0.0, delta=1e-4)
        self.assertAlmostEqual(lo[1], Y0, delta=1e-4)
        self.assertAlmostEqual(lo[2], CZ - 60, delta=1e-4)

    def test_print_fits_face_down(self):
        pr = geo.to_print(self.c, "charger")
        self.assertFits(pr, 250, 250, 250)
        self.assertSize(pr, (120, 120, 25))
        # print frame is (z, y, 25 - x): face skin between tracks on the bed, boss tip at the top
        self.assertInside(pr, (CZ + 15, 100, 0.5))
        self.assertOutside(pr, (CZ, 100, 0.5))  # neck open to the bed
        self.assertInside(pr, (75, 55, 24.5))  # boss ring at insert (y 50, z 75)
        self.assertOutside(pr, (75, 50, 24.5))  # its bolt hole
        self.assertOutside(pr, (CZ + 15, 100, 24.5))

    def test_plate_and_bosses_solid(self):
        self.assertInside(self.c, (17, 60, CZ + 15))
        self.assertInside(self.c, (24, 60, CZ + 15))
        self.assertOutside(self.c, (10, 60, CZ + 15))  # between bosses, below the plate
        self.assertOutside(self.c, (26, 60, CZ + 15))
        self.assertInside(self.c, (24, Y1 - 1, CZ + 15))
        for y, z in HOLES:
            self.assertInside(self.c, (7, y + 5, z))  # inside the boss ring
            self.assertInside(self.c, (0.5, y, z + 5))
            self.assertOutside(self.c, (7, y + 7.3, z))  # just outside the 14 mm boss
            self.assertOutside(self.c, (0.5, y, z - 7.3))
            self.assertInside(self.c, (7, y, z - 6.7))

    def test_bolt_holes_and_counterbores(self):
        hr, br = P.charger_hole_d / 2, P.charger_cbore_d / 2
        cb_x = FACE - P.charger_cbore_depth  # 20.5
        for y, z in HOLES:
            for x in (0.5, 7, 14.5, 17, 20, 22, 24.5):
                self.assertOutside(self.c, (x, y, z))
            for x in (3, 17):  # shank hole wall
                self.assertOutside(self.c, (x, y + hr - 0.2, z))
                self.assertInside(self.c, (x, y + hr + 0.2, z))
                self.assertInside(self.c, (x, y, z - hr - 0.2))
            # counterbore wall, floor and the solid just outside it
            self.assertOutside(self.c, (23, y + br - 0.2, z))
            self.assertInside(self.c, (23, y + br + 0.2, z))
            self.assertOutside(self.c, (21, y, z - br + 0.2))
            self.assertInside(self.c, (21, y, z - br - 0.2))
            self.assertOutside(self.c, (cb_x + 0.2, y + 3, z))
            self.assertInside(self.c, (cb_x - 0.2, y + 3, z))

    def test_bolt_pattern_invariant_under_90_degrees(self):
        pts = set(P.side_insert_pts)
        self.assertEqual(pts, set(HOLES))
        for y, z in P.side_insert_pts:
            ry, rz = CY - (z - CZ), CZ + (y - CY)  # rotate 90 degrees about the plate centre
            self.assertIn((ry, rz), pts)
            self.assertOutside(self.c, (10, ry, rz))
            self.assertInside(self.c, (10, ry + 5, rz))  # boss wall beside the rotated hole

    def test_tracks_necks(self):
        hw = P.tslot_neck_w / 2
        for tz in TRACK_ZS:
            for x in (23.2, 24, 24.9):
                self.assertOutside(self.c, (x, 100, tz))
                self.assertOutside(self.c, (x, 100, tz + hw - 0.2))
                self.assertOutside(self.c, (x, 100, tz - hw + 0.2))
                self.assertInside(self.c, (x, 100, tz + hw + 0.2))
                self.assertInside(self.c, (x, 100, tz - hw - 0.2))

    def test_tracks_channels(self):
        hw = P.tslot_channel_w / 2
        roof = FACE - P.tslot_neck_depth  # 23
        floor = roof - P.tslot_channel_h  # 20.2
        for tz in TRACK_ZS:
            # 3 mm below the face (x = 22), 3 mm off axis: empty inside the channel
            self.assertOutside(self.c, (FACE - 3, 100, tz + 3))
            self.assertOutside(self.c, (FACE - 3, 100, tz - 3))
            # same offset at face depth: skin is solid (the nut is captured)
            self.assertInside(self.c, (FACE - 1, 100, tz + 3))
            self.assertInside(self.c, (FACE - 1, 100, tz - 3))
            # channel side walls
            self.assertOutside(self.c, (22, 100, tz + hw - 0.2))
            self.assertInside(self.c, (22, 100, tz + hw + 0.2))
            self.assertOutside(self.c, (22, 100, tz - hw + 0.2))
            self.assertInside(self.c, (22, 100, tz - hw - 0.2))
            # channel roof and floor
            self.assertOutside(self.c, (roof - 0.2, 100, tz + 3))
            self.assertInside(self.c, (roof + 0.2, 100, tz + 3))
            self.assertOutside(self.c, (floor + 0.2, 100, tz + 3))
            self.assertInside(self.c, (floor - 0.2, 100, tz + 3))
            # tracks do not touch the solid between them
            self.assertInside(self.c, (22, 100, tz + 15))

    def test_tracks_open_low_y_closed_high_y(self):
        stop = Y1 - P.tslot_end_margin  # 152
        for tz in TRACK_ZS:
            for x, dz in ((24, 0), (22, 3), (22, -3), (22, 0)):
                self.assertOutside(self.c, (x, Y0 + 0.3, tz + dz))  # open at the low edge
                self.assertOutside(self.c, (x, stop - 0.3, tz + dz))
            for x, dz in ((22, 3), (22, 0), (24, 0)):
                self.assertInside(self.c, (x, stop + 0.3, tz + dz))
            self.assertInside(self.c, (24, stop + 0.3, tz))
            self.assertInside(self.c, (24, Y1 - 0.3, tz))
            self.assertOutside(self.c, (24, 60, tz))


if __name__ == "__main__":
    unittest.main()
