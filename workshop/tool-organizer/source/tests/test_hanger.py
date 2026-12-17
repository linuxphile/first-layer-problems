import math
import unittest

from organizer import geo
from organizer.params import Params
from organizer.parts import make_fit_test_slice, make_hanger
from tests.helpers import MeshAssertions, report

P = Params()


def _teardrop_area(d):
    r = d / 2
    return 0.75 * math.pi * r ** 2 + r ** 2


def expected_hanger_volume(p):
    """Walls and divider, less slots and holes. Key cones, sockets and the front lip are ignored."""
    w, n = p.module_w, p.bays_per_module
    outer = w * p.depth * p.hanger_h
    cavity = (w - 2 * p.wall_t) * (p.depth - p.wall_t) * (p.hanger_h - p.floor_t - p.hanger_top_t)
    dividers = (n - 1) * p.wall_t * (p.depth - p.wall_t) * (p.hanger_h - p.floor_t - p.hanger_top_t)
    r = p.slot_w / 2
    slot_area = p.slot_w * (p.slot_depth - r) + math.pi * r ** 2 / 2
    slots = n * slot_area * p.floor_t
    rods = len(p.rod_ys) * _teardrop_area(p.rod_d) * (n + 1) * p.wall_t
    hole = math.pi * (p.joint_d / 2) ** 2
    joints = 2 * hole * p.wall_t + len(p.tier_joint_holes) * hole * p.hanger_top_t
    return outer - cavity + dividers - slots - rods - joints


class TestHanger(MeshAssertions, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        geo.reset_scene()
        cls.h = make_hanger(P)

    def test_closed_solid(self):
        r = report(self.h)
        self.assertTrue(r["manifold"])
        self.assertEqual(r["boundary_edges"], 0)

    def test_envelope(self):
        self.assertSize(self.h, (202, 200, 105))

    def test_print_fits(self):
        self.assertFits(geo.to_print(self.h, "hanger"), 250, 250, 250)

    def test_slots_open(self):
        for x in (50, 150):
            self.assertOutside(self.h, (x, 150, 3))
            self.assertInside(self.h, (x, 50, 3))

    def test_strips_and_divider(self):
        self.assertInside(self.h, (100, 150, 3))
        self.assertInside(self.h, (100, 100, 50))
        self.assertInside(self.h, (15, 150, 3))

    def test_no_wall_slots(self):
        self.assertInside(self.h, (62.5, 2, 80))

    def test_rod_holes_through(self):
        for y in (20, 180):
            for x in (2, 100, 198):
                self.assertOutside(self.h, (x, y, 90))

    def test_teardrop_apex_points_print_up(self):
        self.assertOutside(self.h, (2, 20 + 4.8, 90))
        self.assertInside(self.h, (2, 20 - 4.8, 90))

    def test_front_lip_is_ramp(self):
        # Probed on the floor strip between the left slot and the divider (x 70..97.5):
        # x = 100 lies inside the full-depth divider.
        self.assertInside(self.h, (85, 199, 7.5))
        self.assertOutside(self.h, (85, 194, 8.5))

    def test_joint_holes(self):
        for x in (2, 198):
            self.assertOutside(self.h, (x, 100, 50))
        for x in (50, 150):
            self.assertOutside(self.h, (x, 100, 103))
        self.assertInside(self.h, (50, 104, 103))

    def test_keys(self):
        for y in (60, 140):
            self.assertInside(self.h, (201, y, 20))
            self.assertOutside(self.h, (1, y, 20))
            self.assertInside(self.h, (1, y + 6, 20))

    def test_volume_matches_analytic(self):
        v = expected_hanger_volume(P)
        self.assertAlmostEqual(report(self.h)["volume"], v, delta=0.02 * v)

    def test_fit_slice(self):
        # Full tier height, so the top wall joins the end wall and the half divider and holds the two floor
        # strips at the slot width as one piece.
        s = make_fit_test_slice(P)
        r = report(s)
        self.assertTrue(r["manifold"])
        self.assertEqual(r["shells"], 1)
        self.assertSize(s, (100, 20, 105), tol=1e-3)
        self.assertInside(s, (50, 190, P.hanger_h - P.hanger_top_t / 2))  # top wall over the slot


if __name__ == "__main__":
    unittest.main()
