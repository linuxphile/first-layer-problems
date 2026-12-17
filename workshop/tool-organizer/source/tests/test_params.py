import unittest
from dataclasses import replace

from organizer.params import Params

P = Params()


class TestParams(unittest.TestCase):
    def test_defaults_validate(self):
        P.validate()

    def test_derived(self):
        self.assertEqual(P.module_w, 200)
        self.assertAlmostEqual(P.strip_overhang, 27.5)
        self.assertEqual(P.hanger_clear_h, 95)
        self.assertEqual(P.unit_h, 235)

    def test_rod_hole_radial_clearance(self):
        # A rod passes up to 12 printed walls; 0.5 mm radial clearance lets it through them.
        self.assertGreaterEqual((P.rod_d - P.rod_dummy_d) / 2, 0.5)

    def test_tool_layout_battery_below_floor(self):
        y0, y1, z0, z1 = P.tool_yz["battery"]
        self.assertEqual((y0, y1), (P.depth - P.floor_lip_h - P.tool_batt_l, P.depth - P.floor_lip_h))
        self.assertEqual((z0, z1), (-P.tool_batt_drop - P.tool_batt_h, -P.tool_batt_drop))
        by0, by1, bz0, bz1 = P.tool_yz["body"]
        self.assertEqual(by1, y1)  # battery rear in line with the body rear
        self.assertEqual((bz0, bz1), (P.floor_t, P.floor_t + P.tool_body_h))
        ny0, ny1, nz0, nz1 = P.tool_yz["neck"]
        self.assertEqual((ny1, ny1 - ny0, nz0, nz1), (y1 - P.tool_neck_offset, P.tool_neck_l, z1, P.floor_t))

    def test_three_bay_module_rejected(self):
        with self.assertRaisesRegex(ValueError, "hanger.*300"):
            replace(P, bays_per_module=3).validate()

    def test_oversize_depth_or_panel_rejected(self):
        with self.assertRaisesRegex(ValueError, "depth 260"):
            replace(P, depth=260).validate()
        with self.assertRaisesRegex(ValueError, "side_h 252"):
            replace(P, side_h=252).validate()

    def test_unit_taller_than_panel_rejected(self):
        with self.assertRaisesRegex(ValueError, "unit height 255 mm exceeds the side panel height 248 mm"):
            replace(P, shelf_h=150).validate()

    def test_thin_strip_rejected(self):
        with self.assertRaisesRegex(ValueError, "strip"):
            replace(P, slot_w=62).validate()

    def test_neck_clearance_rejected(self):
        with self.assertRaisesRegex(ValueError, "no clearance for the 39.8 mm tool neck"):
            replace(P, tool_neck_w=39.8).validate()

    def test_battery_clearance_rejected(self):
        with self.assertRaisesRegex(ValueError, "battery"):
            replace(P, bay_pitch=95).validate()

    def test_body_width_rejected(self):
        with self.assertRaisesRegex(ValueError, "tool body 92.5 mm does not clear"):
            replace(P, tool_body_w=92.5).validate()

    def test_body_through_wall_rejected(self):
        with self.assertRaisesRegex(ValueError, "wall plane"):
            replace(P, tool_body_l=200).validate()

    def test_neck_past_slot_rejected(self):
        with self.assertRaisesRegex(ValueError, "back of the slot"):
            replace(P, tool_neck_l=90).validate()

    def test_tall_tool_rejected(self):
        with self.assertRaisesRegex(ValueError, "below the hanger rod"):
            replace(P, tool_body_h=90).validate()


if __name__ == "__main__":
    unittest.main()
