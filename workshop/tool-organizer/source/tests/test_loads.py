import unittest

from organizer import loads
from organizer.params import Params

P = Params()
# Design load per module: two tool bays, one shelf cubby, the top shelf (N).
UNIT_LOAD = 2 * 22.2 + 66.7 + 44.5  # 155.6
# Pull-off force at the back plane: load acting depth / 2 out, lever arm unit height 235 less 35 (N).
PULLOFF = UNIT_LOAD * 100 / 200  # 77.8


class TestLoads(unittest.TestCase):
    def test_floor_strip(self):
        self.assertAlmostEqual(loads.floor_strip_stress(P), 1.02, delta=0.05)

    def test_top_shelf_deflection_matches_hand_calculation(self):
        # Plate only: 5 W L^3 / (384 E b t^3 / 12), L = 190, b = 200, t = 6.
        hand = 5 * 44.5 * 190 ** 3 / (384 * 2000 * 200 * 6 ** 3 / 12)
        self.assertAlmostEqual(loads.top_shelf_deflection(P), hand, delta=0.05)

    def test_top_shelf_deflection_under_1mm(self):
        self.assertLess(loads.top_shelf_deflection(P), 1.0)

    def test_back_wall_pulloff_matches_hand_calculation(self):
        # Section joining the shelf back wall: top wall 200 x 6, floor 200 x 4, two end walls 5 x 130.
        area = 200 * (6 + 4) + 2 * 5 * 130  # 3300 mm^2
        self.assertAlmostEqual(loads.back_wall_pulloff_stress(P), PULLOFF / area, places=6)

    def test_rod_tension_matches_hand_calculation(self):
        for modules in (1, 2, 4):
            self.assertAlmostEqual(loads.rod_tension(P, modules), modules * PULLOFF / 2, places=6)

    def test_back_wall_under_point_one(self):
        self.assertLess(loads.back_wall_pulloff_stress(P), 0.1)

    def test_safety_factors(self):
        sf = loads.safety_factors(P)
        self.assertGreaterEqual(sf["floor_strip"], 5)
        self.assertGreaterEqual(sf["top_shelf"], 5)
        self.assertGreaterEqual(sf["back_wall"], 10)


if __name__ == "__main__":
    unittest.main()
