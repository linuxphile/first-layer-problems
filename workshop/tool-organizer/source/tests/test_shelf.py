import math
import unittest

from organizer import geo
from organizer.params import Params
from organizer.parts import make_shelf
from tests.helpers import MeshAssertions, report

P = Params()
LOCAL_SLOT_ZS = P.wall_slot_zs_local  # 20 and 95
ROD_Z = P.shelf_rod_z_local  # 115


def _teardrop_area(d):
    r = d / 2
    return 0.75 * math.pi * r ** 2 + r ** 2


def expected_shelf_volume(p):
    """Shell, ribs, less wall slots, rod holes and floor joint holes. Key cones, sockets and the
    rod notches in the ribs are ignored."""
    w, d, h = p.module_w, p.depth, p.shelf_h
    outer = w * d * h
    cavity = (w - 2 * p.wall_t) * (d - p.wall_t) * (h - p.shelf_floor_t - p.shelf_top_t)
    ribs = p.shelf_rib_count * p.shelf_rib_w * (d - p.wall_t) * p.shelf_rib_h
    slots = len(p.wall_slot_xs) * len(p.wall_slot_zs) * p.wall_slot_l * p.wall_slot_w * p.wall_t
    rods = len(p.rod_ys) * _teardrop_area(p.rod_d) * 2 * p.wall_t
    hole = math.pi * (p.joint_d / 2) ** 2
    joints = 2 * hole * p.wall_t + len(p.tier_joint_holes) * hole * p.shelf_floor_t
    return outer - cavity + ribs - slots - rods - joints


class TestShelf(MeshAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.s = make_shelf(P)

    def test_closed_solid(self):
        r = report(self.s)
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)

    def test_envelope(self):
        self.assertSize(self.s, (202, 200, 130))

    def test_print_fits(self):
        self.assertFits(geo.to_print(self.s, "shelf"), 250, 250, 250)

    def test_cubby_open(self):
        self.assertOutside(self.s, (100, 150, 60))
        self.assertOutside(self.s, (100, 100, 60))

    def test_floor_has_no_slots(self):
        self.assertInside(self.s, (50, 150, 2))
        self.assertInside(self.s, (100, 150, 2))

    def test_ribs_under_top_wall(self):
        z = P.shelf_h - P.shelf_top_t - 4
        for x in (50, 100, 150):
            self.assertInside(self.s, (x, 100, z))
            self.assertInside(self.s, (x, 190, z))
            self.assertInside(self.s, (x, 8, z))
            half = P.shelf_rib_w / 2
            self.assertInside(self.s, (x - half + 0.3, 100, z))
            self.assertInside(self.s, (x + half - 0.3, 100, z))
            self.assertOutside(self.s, (x - half - 0.3, 100, z))
            self.assertOutside(self.s, (x + half + 0.3, 100, z))
        for x in (25, 75, 125, 175):
            self.assertOutside(self.s, (x, 100, z))

    def test_rib_height(self):
        x, top = 100, P.shelf_h - P.shelf_top_t
        self.assertInside(self.s, (x, 100, top - P.shelf_rib_h + 0.5))
        self.assertOutside(self.s, (x, 100, top - P.shelf_rib_h - 0.5))

    def test_rib_ends_flush_with_front(self):
        z = P.shelf_h - P.shelf_top_t - 4
        self.assertInside(self.s, (100, P.depth - 0.5, z))

    def test_wall_slots(self):
        for z in LOCAL_SLOT_ZS:
            self.assertOutside(self.s, (62.5, 2, z))
            self.assertInside(self.s, (75, 2, z))
            # both ends of the slot at x = 12.5 and both of its edges in z
            self.assertOutside(self.s, (12.5 - P.wall_slot_l / 2 + 0.5, 2, z))
            self.assertOutside(self.s, (12.5 + P.wall_slot_l / 2 - 0.5, 2, z))
            self.assertInside(self.s, (12.5 - P.wall_slot_l / 2 - 0.5, 2, z))
            self.assertInside(self.s, (12.5 + P.wall_slot_l / 2 + 0.5, 2, z))
            self.assertOutside(self.s, (62.5, 2, z + P.wall_slot_w / 2 - 0.3))
            self.assertOutside(self.s, (62.5, 2, z - P.wall_slot_w / 2 + 0.3))
            self.assertInside(self.s, (62.5, 2, z + P.wall_slot_w / 2 + 0.3))
            self.assertInside(self.s, (62.5, 2, z - P.wall_slot_w / 2 - 0.3))
        self.assertEqual(len(P.wall_slot_xs), 8)
        self.assertOutside(self.s, (187.5, 2, LOCAL_SLOT_ZS[0]))

    def test_slots_stop_at_back_wall(self):
        self.assertInside(self.s, (62.5, 2, 60))

    def test_rod_holes_through(self):
        for y in (20, 180):
            for x in (2, 100, 198):
                self.assertOutside(self.s, (x, y, ROD_Z))

    def test_rod_clears_ribs(self):
        for x in (50, 100, 150):
            self.assertOutside(self.s, (x, 20, ROD_Z + 3))
            self.assertInside(self.s, (x, 20, ROD_Z + 6))
            # At ROD_Z + 2.2 the teardrop flank of the 9.0 mm hole reaches y = 24.16 and a plain circle only
            # 23.93.
            self.assertOutside(self.s, (x, 24.05, ROD_Z + 2.2))
            self.assertInside(self.s, (x, 24.3, ROD_Z + 2.2))

    def test_joint_holes(self):
        for x in (50, 150):
            self.assertOutside(self.s, (x, 100, 2))
            self.assertInside(self.s, (x + 4, 100, 2))
            self.assertInside(self.s, (x, 104, 2))
        for x in (2, 198):
            self.assertOutside(self.s, (x, 100, 65))

    def test_keys(self):
        for y in (60, 140):
            self.assertInside(self.s, (201, y, 20))
            self.assertOutside(self.s, (1, y, 20))
            self.assertInside(self.s, (1, y + 6, 20))

    def test_volume_matches_analytic(self):
        v = expected_shelf_volume(P)
        self.assertAlmostEqual(report(self.s)["volume"], v, delta=0.02 * v)


if __name__ == "__main__":
    unittest.main()
